from pathlib import Path
from playwright.sync_api import sync_playwright
import json,tempfile,hashlib,traceback
root=Path(__file__).resolve().parent.parent;report={'checks':{},'errors':[],'scope':'Chromium secure loopback URL fulfilled from local HTML by test harness; no network server; actual browser WebCrypto and download/upload; not Windows file://'}
def ck(n,v):
 assert v,n
 report['checks'][n]=True;print(n,flush=True)
try:
 with sync_playwright() as p,tempfile.TemporaryDirectory() as td:
  td=Path(td);b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);c=b.new_context(accept_downloads=True,viewport={'width':1100,'height':900});page=c.new_page();page.on('pageerror',lambda e:report['errors'].append(str(e)));url='http://localhost/backup-test';requests=[]
  def route(r):
   if r.request.url==url:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=(root/'暗号化バックアップ.html').read_text())
   else:requests.append(r.request.url);r.abort()
  c.route('**/*',route);page.goto(url);ck('webcrypto_available',page.evaluate('!!crypto.subtle'));raw=(json.dumps({'format':'hakodate-offline-experiment','participantId':'1','studyMode':'main','state':'completed','surveys':{'post':{'C7':'模擬回答'}}},ensure_ascii=False,indent=2)+'\n').encode();f=td/'1.json';f.write_bytes(raw);pw='test only passphrase 2026';page.locator('#file').set_input_files(str(f));page.locator('#password').fill(pw);page.locator('#confirm').fill('wrong');page.locator('#run').click();ck('confirmation_mismatch','一致しません' in page.locator('#status').inner_text());page.locator('#confirm').fill(pw)
  with page.expect_download(timeout=30000) as dl:page.locator('#run').click()
  enc=td/dl.value.suggested_filename;dl.value.save_as(enc);ck('encrypted_filename',enc.name=='1.json.enc.json');ck('encrypted_not_plaintext','模擬回答' not in enc.read_text());page.locator('#status').filter(has_text='復元照合成功').wait_for();ck('original_hash_display',hashlib.sha256(raw).hexdigest() in page.locator('#status').inner_text());ck('password_cleared',page.locator('#password').input_value()=='');page.screenshot(path=str(root/'RC5_BACKUP_SCREEN.png'),full_page=True)
  page.locator('[value=decrypt]').check();page.locator('#file').set_input_files(str(enc));page.locator('#password').fill('incorrect passphrase 2026');page.locator('#run').click();page.locator('#status').filter(has_text='失敗').wait_for();ck('wrong_password_visible','復元できません' in page.locator('#status').inner_text());page.locator('#password').fill(pw)
  with page.expect_download(timeout=30000) as dl:page.locator('#run').click()
  restored=td/'restored.json';dl.value.save_as(restored);ck('restored_filename',dl.value.suggested_filename=='1.json');ck('restored_bytes',restored.read_bytes()==raw);page.locator('#status').filter(has_text='復元成功').wait_for();ck('restored_hash_display',hashlib.sha256(raw).hexdigest() in page.locator('#status').inner_text());ck('no_external_requests',not [x for x in requests if x!='http://localhost/favicon.ico']);ck('no_page_errors',not report['errors']);b.close()
except Exception as e:report['error']=str(e);traceback.print_exc()
report['passed']='error' not in report;(root/'RC5_BACKUP_BROWSER_REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(0 if report['passed'] else 1)
