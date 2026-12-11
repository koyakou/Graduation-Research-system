from pathlib import Path
import json,re,tempfile,csv,traceback
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent.parent
h=(root/'admin.html').read_text();scripts=re.findall(r'<script>(.*?)</script>',h,re.S);schema=json.loads(re.search(r'const SurveySchema = (.*?);',scripts[0],re.S)[1]);K=json.loads(re.search(r'const KnowledgeSchema = (.*?);',scripts[0],re.S)[1]);version='1.0.0-rc4+0.7.0-final';at='2026-12-10T00:00:00Z';report={'checks':{},'scope':'synthetic 12 participant records, actual admin HTML/scripts; no actual participant data','errors':[]}
def ck(k,v):
 assert v,k
 report['checks'][k]=True;print('PASS',k,flush=True)
def make(n,state='completed',mode='main'):
 r={'format':'hakodate-offline-experiment','version':version,'surveyVersion':schema['version'],'knowledgeVersion':K['version'],'participantId':str(n),'studyMode':mode,'state':state,'consentAt':at,'updatedAt':at,'exportedAt':at,'surveys':{},'events':[],'session':None,'drafts':{}}
 for phase in ['pre','post'] if state=='completed' else ['pre'] if state=='withdrawn' else []:
  answers={k:('yes' if schema['questions'][k]['type']=='yesno' else '=模擬回答' if schema['questions'][k]['type']=='text' else 'unknown' if k=='B1-a' and n==1 else 3 if phase=='pre' else 4) for k in schema[phase]}
  data={'surveyVersion':schema['version'],'knowledgeVersion':K['version'],'answers':answers,'knowledgeAnswers':{q['id']:('E' if phase=='pre' else 'BCADBCAD'[i]) for i,q in enumerate(K['questions'])},'submittedAt':at};r['surveys'][phase]=data;r['events'].append({'seq':len(r['events'])+1,'kind':'survey_'+phase,'clientAt':at,'detail':data})
 if state=='completed':r['session']={'version':version,'participantId':str(n),'completed':True,'trials':[]}
 if state=='withdrawn':r['events'].append({'seq':len(r['events'])+1,'kind':'withdraw','clientAt':at,'detail':{}})
 if n in [1,11] and state in ['completed','withdrawn']:
  base={'bus':7.0,'congestion':7.1,'co2':438.6,'od':{'hash':123}}
  result={'bus':9.3,'congestion':6.8,'co2':430.5,'od':{'hash':123}}
  r['session']={'version':version,'participantId':str(n),'completed':state=='completed','baseline':base,'baselineDurationMs':1000,'trials':[{'number':1,'names':['バスの運賃を下げる'],'cost':1,'durationMs':1000,'result':result,'assessment':{'achieved':True}}]}
  r['events'].insert(-1,{'kind':'trial_complete','clientAt':at,'detail':{'trial':1,'durationMs':1000}})
  for i,e in enumerate(r['events']):e['seq']=i+1
 r['eventCount']=len(r['events']);return r
try:
 with sync_playwright() as p,tempfile.TemporaryDirectory() as td:
  td=Path(td);b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);c=b.new_context(offline=True,accept_downloads=True,viewport={'width':1366,'height':768});page=c.new_page();page.on('pageerror',lambda e:report['errors'].append(str(e)));page.goto('about:blank');page.set_content(re.sub(r'<script>.*?</script>','',h,flags=re.S));[page.add_script_tag(content=s) for s in scripts];page.locator('#adminMode').select_option('main');paths=[]
  for n in range(1,13):
   state='completed' if n<=10 else 'withdrawn' if n==11 else 'active';name=str(n)+('' if n<=10 else '_withdrawn' if n==11 else '_in-progress')+'.json';f=td/name;f.write_text(json.dumps(make(n,state),ensure_ascii=False));paths.append(str(f))
  page.locator('#files').set_input_files(paths);page.locator('#count').filter(has_text='12件（完了 10件）').wait_for();ck('12_imported_10_completed',page.locator('#rows tr').count()==12);ck('knowledge_completed_only','完了 10件' in page.locator('#knowledgeSummary').inner_text() and '0.00 → 事後 8.00' in page.locator('#knowledgeSummary').inner_text());ck('unknown_excluded',page.locator('#analysis tr').first.locator('td').nth(3).inner_text()=='1 / 1' and page.locator('#analysis tr').first.locator('td').nth(4).inner_text()=='1.00 / 9');ck('ratings_completed_only','4.00 / 10' in page.locator('#gameRatings tr').first.inner_text());page.screenshot(path=str(root/'RC6_TEST_ADMIN_MULTI.png'),full_page=True)
  for kind,expected in [('knowledge_summary',10),('knowledge',160),('ratings',5),('paired',119),('status',12)]:
   with page.expect_download() as d:page.locator(f'[data-export="{kind}"]').click()
   f=td/d.value.suggested_filename;d.value.save_as(f);rows=list(csv.DictReader(f.open(encoding='utf-8-sig')));ck(kind+'_row_count',len(rows)==expected)
  ck('withdrawn_details_disabled',page.locator('#rows tr').nth(10).get_by_role('button',name='表示').is_disabled())
  ck('withdrawn_payload_not_retained',page.evaluate("()=>!records.get('11').surveys.pre&&records.get('11').events.length===0"))
  for kind in ['surveys','trials','events','timing','knowledge','all','status']:
   content=page.evaluate('kind=>{const orig=download;let out;try{download=(n,c,t)=>{out=c};exportData(kind);return out;}finally{download=orig;}}',kind)
   if kind=='all':ck('all_completed_only',len(json.loads(content)['participants'])==10 and all(x['state']=='completed' for x in json.loads(content)['participants']))
   else:
    rows=list(csv.DictReader(content.lstrip('\ufeff').splitlines()))
    if kind=='surveys':ck('formula_text_prefix',all(row['answer']=='文字列: =模擬回答' for row in rows if row['question_id']=='C7'))
    if kind=='status':ck('status_all_12',len(rows)==12 and set(rows[0])=={'participant_id','state'})
    else:ck(kind+'_export_completed_only',bool(rows) and all(row['state']=='completed' and int(row['participant_id'])<=10 for row in rows))
  for n,mut,msg in [(15,lambda r:r.update(participantId=15),'形式・版'),(16,lambda r:r['events'][0].update(clientAt='bad'),'行動ログの連番'),(17,lambda r:r.update(updatedAt='bad'),'出力情報'),(18,lambda r:r['session'].update(trials=[{'number':1,'names':['バスの運賃を下げる'],'cost':2}]),'試行番号・予算・OD')]:
   bad=make(n);mut(bad);f=td/f'{n}.json';f.write_text(json.dumps(bad));page.locator('#files').set_input_files(str(f));page.locator('#messages').filter(has_text=msg).wait_for();ck('invalid_record_'+str(n),page.locator('#rows tr').count()==12)
  page.locator('#files').set_input_files(paths[0]);page.locator('#messages').filter(has_text='同じ被験者番号').wait_for();ck('duplicate_rejected',page.locator('#rows tr').count()==12)
  f=td/'pilot_1.json';f.write_text(json.dumps(make(1,mode='pilot')));page.locator('#files').set_input_files(str(f));page.locator('#messages').filter(has_text='記録区分').wait_for();ck('wrong_mode_rejected',page.locator('#rows tr').count()==12)
  bad=make(13);bad['surveys']['pre']['knowledgeAnswers']['Q1']='Z';f=td/'13.json';f.write_text(json.dumps(bad));page.locator('#files').set_input_files(str(f));page.locator('#messages').filter(has_text='理解度テスト回答が不正').wait_for();ck('invalid_answer_rejected',page.locator('#rows tr').count()==12)
  bad=json.loads(json.dumps(make(14)));bad['surveys']['pre']['answers']['A2']=4;f=td/'14.json';f.write_text(json.dumps(bad));page.locator('#files').set_input_files(str(f));page.locator('#messages').filter(has_text='回答と行動ログが一致しません').wait_for();ck('inconsistent_log_rejected',page.locator('#rows tr').count()==12)
  a=page.evaluate('exposureAnalysis()');ck('exposure_six_policies',len(a)==6 and all(x['total']==10 for x in a));ck('exposure_only_completed',a[1]['exposed']['n']==1 and a[1]['trials']==1 and a[1]['unexposed']['n']==9);ck('exposure_empty_group_null',a[0]['exposed']['n']==0 and a[0]['exposed']['mean'] is None and a[0]['exposed']['pairedN']==0);ck('exposure_table',page.locator('#exposureRows tr').count()==6);ck('exposure_paired_change',a[1]['exposed']['mean']==1 and a[1]['unexposed']['mean']==1)
  with page.expect_download() as d:page.locator('[data-export="exposure"]').click()
  f=td/d.value.suggested_filename;d.value.save_as(f);rows=list(csv.DictReader(f.open(encoding='utf-8-sig')));ck('exposure_csv',len(rows)==6 and rows[1]['executed_participants_n']=='1' and rows[1]['not_executed_participants_n']=='9' and rows[0]['executed_mean_change']=='')
  # Additional isolated in-memory fixture: repeated execution, combined policy, unknown and zero trials.
  extra=page.evaluate("""()=>{const r=records.get('1'),old=JSON.parse(JSON.stringify(r));try{r.session.trials.push({...r.session.trials[0],names:['バスの運賃を下げる','道路の車線数を増やす']});r.surveys.pre.answers['B2-b']='unknown';return exposureAnalysis();}finally{records.set('1',old);}}""");ck('exposure_repeat_deduplicates',extra[1]['exposed']['n']==1 and extra[1]['trials']==2);ck('exposure_combination_counts_both',extra[3]['exposed']['n']==1 and extra[3]['trials']==1);ck('exposure_unknown_excluded',extra[1]['exposed']['pairedN']==0 and extra[1]['exposed']['mean'] is None and extra[1]['exposed']['preUnknown']==1)
  page.locator('#adminMode').select_option('pilot');ck('exposure_cleared',page.evaluate('exposureAnalysis().every(x=>x.total===0)'))
  page.locator('#adminMode').select_option('pilot');ck('mode_switch_clears' ,page.locator('#rows tr').count()==0);ck('no_js_errors',not report['errors']);b.close()
except Exception as e:report['error']=str(e);traceback.print_exc()
report['passed']='error' not in report;(root/'RC6_ADMIN_REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(0 if report['passed'] else 1)
