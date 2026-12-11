"""Candidate intersections only; not confirmed census counter locations."""
import csv,json,re,unicodedata,sys,collections
from pathlib import Path
root=Path(__file__).resolve().parent.parent
src=Path(sys.argv[1])
raw=json.loads((root/'source/hakodate_roads_raw.json').read_text())['elements']
coords={e['id']:[e['lon'],e['lat']] for e in raw if e['type']=='node'}
ways=[e for e in raw if e['type']=='way' and e.get('tags',{}).get('highway') in {'motorway','trunk','primary','secondary','tertiary','unclassified','residential','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}]
def norm(s):return unicodedata.normalize('NFKC',s or '').replace(' ','').replace('一般国道','国道')
def nodes_for(s):
 s=norm(s)
 if not s:return set()
 aliases={'国道5号(函館新道)':{'函館新道'},'国道228号(函館江差道)':{'函館江差自動車道','函館茂辺地道路'},'国道278号(函館新外環状道路)':{'函館新外環状道路','空港道路'},'待岬函館停車場線':{'立待岬函館停車場線'}}
 names=aliases.get(s,{s});out=set()
 for w in ways:
  tags=w['tags'];n=set(norm(tags.get(k)) for k in ('name','name:ja','alt_name'))
  n|={part for name in list(n) for part in name.split(';')}
  if names&n:out.update(w['nodes'])
 return out
with src.open(encoding='cp932') as f: sections=[r for r in csv.DictReader(f) if r['市区町村コード']=='1202']
rows=[];points=[];cache={}
def get(s):
 if s not in cache:cache[s]=nodes_for(s)
 return cache[s]
for r in sections:
 route=r['路線名'];base=get(route);out={'区間番号':r['交通調査基本区間番号'],'路線名':route,'区間延長km':r['区間延長（ｋｍ）'],'路線名一致OSMノード数':len(base)}
 for side in ['起点側','終点側']:
  other=r[side+'／路線名等'];same=norm(route)==norm(other);c=sorted(base&get(other)) if other and not same else []
  out.update({side+'接続路線':other,side+'備考':r[side+'／備考'],side+'候補数':len(c),side+'候補状態':'同一路線のため識別不可' if same else '候補1件・未確定' if len(c)==1 else '複数候補・未確定' if c else '候補なし'})
  for n in c:
   if n in coords:points.append({'区間番号':out['区間番号'],'側':side,'路線名':route,'接続路線':other,'OSMノードID':n,'経度':coords[n][0],'緯度':coords[n][1],'状態':'接続点候補・観測地点ではない'})
 rows.append(out)
for name,data in [('RC3C_実測区間端点照合.csv',rows),('RC3C_端点座標候補.csv',points)]:
 with (root/name).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
summary={'sections':len(rows),'routeNameMatches':sum(r['路線名一致OSMノード数']>0 for r in rows),'endpointCandidates':sum(r[s+'候補数']>0 for r in rows for s in ['起点側','終点側']),'uniqueEndpointCandidates':sum(r[s+'候補数']==1 for r in rows for s in ['起点側','終点側']),'bothEndpointsCandidates':sum(r['起点側候補数']>0 and r['終点側候補数']>0 for r in rows),'bothUniqueCandidates':sum(r['起点側候補数']==1 and r['終点側候補数']==1 for r in rows),'candidateRows':len(points),'confirmedCounterLocations':0,'method':'exact normalized route names and shared OSM node IDs; same-name junctions excluded; no geographic or direction confirmation'}
(root/'RC3C_CENSUS_ENDPOINT_REPORT.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(summary)
