#!/usr/bin/env python3
"""Deterministic residual/near-miss samples for human coverage auditing, not recall estimates."""
import csv,json,pathlib,random,subprocess,sys,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).parent))
from scan_posts import pg_env,ANCHOR,BASE,OUT as LOCAL
from analyze_posts import matched
from text import normalize
ROOT=BASE/'datasets/claims-corpus/refinement';SHARE=ROOT/'handoff'
def main():
 e=pg_env();r=subprocess.run(['psql','-X','-q','-Atc','SELECT max(id) FROM public.posts'],env=e,capture_output=True,text=True,check=True);maxid=int(r.stdout.strip());ids=random.Random(42026).sample(range(1,maxid+1),6000)
 sql="COPY (SELECT id::text,tweet_id,lid,created_at::text,text FROM public.posts WHERE id=ANY(ARRAY["+','.join(map(str,ids))+"]::bigint[]) AND text IS NOT NULL AND NOT (text ~* '"+ANCHOR.replace("'","''")+"') ORDER BY md5(id::text||'42026') LIMIT 300) TO STDOUT WITH(FORMAT CSV,HEADER TRUE)"
 r=subprocess.run(['psql','-X','-q','-v','ON_ERROR_STOP=1','-c',sql],env=e,capture_output=True,text=True,check=True);(LOCAL/'outside_prefilter_sample.csv').write_text(r.stdout)
 outside=list(csv.DictReader(r.stdout.splitlines()));seen=set();selected=[]
 for row in outside:
  key=row['tweet_id'] or row['lid']+'|'+row['created_at']+'|'+row['text']
  if key in seen:continue
  seen.add(key);selected.append(dict(stratum='outside_prefilter',post_id=row['tweet_id'] or '',source_row_id=row['id'],lid=row['lid'],date=row['created_at'],post_text=row['text'],contains_any_target_claim='',new_claim_family='',reviewer='',notes=''))
  if len(selected)>=200:break
 near={}
 for row in csv.DictReader((LOCAL/'lexical_prefilter.csv').open(newline='')):
  t=normalize(row['text'])[0]
  if matched(t):continue
  key=row['tweet_id'] or row['lid']+'|'+row['created_at']+'|'+t
  digest=hashlib.sha256(key.encode()).hexdigest()
  if digest.startswith('00') and (key not in near or len(row['text'])>len(near[key]['text'])):near[key]=row
 for key,row in sorted(near.items(),key=lambda kv:hashlib.sha256(kv[0].encode()).hexdigest())[:200]:selected.append(dict(stratum='prefilter_near_miss',post_id=row['tweet_id'] or '',source_row_id=row['id'],lid=row['lid'],date=row['created_at'],post_text=row['text'],contains_any_target_claim='',new_claim_family='',reviewer='',notes=''))
 for path,withtext in [(LOCAL/'residual_coverage_sample_WITH_TEXT.csv',True),(SHARE/'residual_coverage_sample_IDS_ONLY.csv',False)]:
  rows=selected if withtext else [{k:v for k,v in r.items() if k!='post_text'} for r in selected]
  with path.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 (SHARE/'residual_sampling.json').write_text(json.dumps({'rows':len(selected),'by_stratum':{s:sum(r['stratum']==s for r in selected) for s in ['outside_prefilter','prefilter_near_miss']},'method':'Outside sample: 6000 uniformly sampled raw ID positions from [1,max(id)] with seed 42026, existing nonmatching rows sorted by MD5 and deduplicated before selecting 200. Near-miss sample: deterministic SHA256-prefix sample of prefilter rows with no family match, deduplicated and capped at 200. Raw ID gaps and raw-row duplication affect inclusion probabilities.','interpretation':'Exploratory human recall/discovery audit only; no semantic labels assigned. Not a representative unique-tweet sample or a statistical recall estimate.'},indent=2)+'\n');print('Residual review rows',len(selected))
if __name__=='__main__':main()
