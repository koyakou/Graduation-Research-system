from pathlib import Path
from playwright.sync_api import sync_playwright
import json,base64,re,traceback
root=Path(__file__).resolve().parent.parent;report={'checks':{},'errors':[],'requests':[],'scope':'Chromium in-memory offline drawing test with mock localStorage; not Windows or real experiment'}
def ck(k,v):
 report['checks'][k]=bool(v);assert v,k
try:
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);c=b.new_context(viewport={'width':1366,'height':768},offline=True);page=c.new_page();page.on('pageerror',lambda e:report['errors'].append(str(e)));c.on('request',lambda r:report['requests'].append(r.url) if r.url.startswith(('http:','https:')) else None)
  page.goto('about:blank');html=(root/'index.html').read_text();scripts=re.findall(r'<script>(.*?)</script>',html,re.S);page.set_content(re.sub(r'<script>.*?</script>','',html,flags=re.S));page.evaluate('''()=>{const m=new Map();Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k)}})}''')
  for script in scripts:page.add_script_tag(content=script)
  counts=page.evaluate('''()=>({nodes:nodes.length,edges:edges.length,added:rawCandidateEdges.length,missing:edges.filter(e=>!mapRoadKeys.has(segmentKey(nodes[e.i].p,nodes[e.j].p))&&!mapCoveredByOriginal(nodes[e.i].p,nodes[e.j].p)).length})''');report['counts']=counts;ck('graph',counts['nodes']==48512 and counts['edges']==106169 and counts['added']==18485);ck('all_graph_edges_drawn',counts['missing']==0);ck('warning',page.get_by_text('道路ネットワーク検証版：本番実験使用不可。',exact=False).is_visible());ck('title',page.locator('#startGame').is_visible());ck('national_labels',page.evaluate("()=>['227','278'].every(r=>nationalRoadLabels.some(a=>a[0]===r))"));ck('display_no_exact_duplicates',page.evaluate("()=>new Set(reviewedDisplayRoads.map(r=>segmentKey(...r[2]))).size===reviewedDisplayRoads.length"))
  for name,lon,lat,mpp in [('west',140.70845,41.81480,3.0),('northeast',140.79652,41.80655,3.0)]:
   im=page.evaluate('''([lon,lat,mpp])=>{viewW=1000;viewH=700;scale=1/mpp/10;zoom=10;ox=-(lon-(minX+maxX)/2)*83000*scale*zoom;oy=(lat-(minY+maxY)/2)*111000*scale*zoom;roadLayer.width=viewW;roadLayer.height=viewH;background();return roadLayer.toDataURL()}''',[lon,lat,mpp]);(root/f'REVIEW_{name}.png').write_bytes(base64.b64decode(im.split(',')[1]));ck(name+'_rendered',len(im)>10000)
  ck('no_page_errors',not report['errors']);ck('no_external_requests',not report['requests']);b.close()
except Exception as e:report['error']=str(e);traceback.print_exc()
report['passed']='error' not in report;(root/'REVIEW_BROWSER_REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False));raise SystemExit(0 if report['passed'] else 1)
