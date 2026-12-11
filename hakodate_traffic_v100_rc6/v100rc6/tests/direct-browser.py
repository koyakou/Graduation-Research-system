from pathlib import Path
from playwright.sync_api import sync_playwright
import json,tempfile,traceback
root=Path(__file__).resolve().parent.parent
r={'scope':'Linux Chromium file://, real browser localStorage and reload; synthetic participant only; not Windows','checks':{},'errors':[],'externalRequests':[]}
def ck(k,v):
 r['checks'][k]=bool(v);print(k,v,flush=True);assert v,k
try:
 with sync_playwright() as p, tempfile.TemporaryDirectory() as td:
  b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);c=b.new_context(viewport={'width':1366,'height':768},offline=True,accept_downloads=True);page=c.new_page();page.on('pageerror',lambda e:r['errors'].append(str(e)));c.on('request',lambda req:r['externalRequests'].append(req.url) if req.url.startswith(('http:','https:')) else None);page.on('dialog',lambda d:d.accept());page.goto((root/'index.html').as_uri(),wait_until='domcontentloaded',timeout=12000);ck('file_open',page.locator('#startGame').is_visible());ck('real_localStorage',page.evaluate("()=>{localStorage.setItem('direct_test','1');const ok=localStorage.getItem('direct_test')==='1';localStorage.removeItem('direct_test');return ok}"));page.locator('#participantConsent').check();page.locator('#participantCode').fill('999999');page.locator('#startGame').click();page.wait_for_selector('[role=dialog] fieldset');ck('pre_questions',page.locator('[role=dialog] fieldset').count()==23);ck('actual_record',page.evaluate("()=>JSON.parse(localStorage.getItem('hakodate-offline-v100-rc4-numbered')).participantId==='999999'"));page.reload(wait_until='domcontentloaded',timeout=12000);ck('persisted_after_reload',page.evaluate("()=>JSON.parse(localStorage.getItem('hakodate-offline-v100-rc4-numbered')).participantId==='999999'"));ck('no_external_requests',not r['externalRequests']);ck('no_page_errors',not r['errors']);b.close()
except Exception as e:r['error']=str(e);traceback.print_exc()
r['passed']='error' not in r;(root/'DIRECT_BROWSER_REPORT.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(json.dumps(r,ensure_ascii=False),flush=True);raise SystemExit(0 if r['passed'] else 1)
