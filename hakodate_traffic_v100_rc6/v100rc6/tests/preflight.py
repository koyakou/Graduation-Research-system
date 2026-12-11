from pathlib import Path
from playwright.sync_api import sync_playwright
import json,re,tempfile,traceback
root=Path(__file__).resolve().parent.parent
r={'scope':'Chromium about:blank; simulated localStorage and reload; actual browser JSON download/upload. Direct file test reported separately.','checks':{},'errors':[]}
def ck(k,v):
 r['checks'][k]=bool(v);print(k,v,flush=True);assert v,k
try:
 with sync_playwright() as p,tempfile.TemporaryDirectory() as td:
  b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);c=b.new_context(offline=True,accept_downloads=True);page=c.new_page();page.on('pageerror',lambda e:r['errors'].append(str(e)))
  # Direct file navigation is an independent check; do not alter browser policies.
  try:
   page.goto((root/'実機チェック.html').as_uri(),wait_until='domcontentloaded',timeout=10000)
   r['directFile']={'opened':page.locator('#write').is_visible()}
  except Exception as e:r['directFile']={'opened':False,'error':str(e)}
  page.close();page=c.new_page();page.on("pageerror",lambda e:r["errors"].append(str(e)))
  h=(root/'実機チェック.html').read_text();script=re.search(r'<script>(.*?)</script>',h,re.S)[1]
  def load(initial=None):
   page.goto('about:blank');page.set_content(re.sub(r'<script>.*?</script>','',h,flags=re.S));page.evaluate('''initial=>{const m=new Map(Object.entries(initial||{}));window.failWrites=false;Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>{if(window.failWrites)throw Error('test quota');m.set(k,String(v))},removeItem:k=>m.delete(k)}});window.testStorage=()=>Object.fromEntries(m);}''',initial);page.add_script_tag(content=script)
  load({'unrelated':'preserve'});ck('initial_not_passed','未完了' in page.locator('#result').inner_text());page.evaluate('window.failWrites=true');page.locator('#write').click();ck('write_failure_visible','失敗' in page.locator('#storage').inner_text() and page.locator('#download').is_disabled());page.evaluate('window.failWrites=false');page.locator('#write').click();ck('write_success','成功' in page.locator('#storage').inner_text());ck('reload_required',page.locator('#download').is_disabled());data=page.evaluate('testStorage()');load(data);ck('reload_recognized','再読み込み後' in page.locator('#storage').inner_text());withname='RC3_保存テスト.json'
  with page.expect_download() as d:page.locator('#download').click()
  f=Path(td)/d.value.suggested_filename;d.value.save_as(f);ck('filename',f.name==withname);wrong=Path(td)/'wrong.json';wrong.write_bytes(f.read_bytes());page.locator('#file').set_input_files(str(wrong));page.locator("#verify").filter(has_text="失敗").wait_for();ck('wrong_name_rejected','未完了' in page.locator('#result').inner_text());page.locator('#file').set_input_files(str(f));page.locator("#result").filter(has_text="合格").wait_for();ck('verified','一致' in page.locator('#verify').inner_text());page.screenshot(path=str(root/'TEST_PREFLIGHT.png'),full_page=True)
  with page.expect_download() as d:page.locator('#report').click()
  out=Path(td)/d.value.suggested_filename;d.value.save_as(out);ck('report_passed',json.loads(out.read_text())['passed']);page.locator('#reset').click();ck('reset_only_own_key',page.evaluate('testStorage()')=={'unrelated':'preserve'});ck('no_errors',not r['errors']);b.close()
except Exception as e:r['error']=str(e);traceback.print_exc()
r['passed']='error' not in r;(root/'PREFLIGHT_TEST_REPORT.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(0 if r['passed'] else 1)
