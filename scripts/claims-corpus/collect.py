#!/usr/bin/env python3
"""Collect upstream claim data without hydrating posts or downloading model assets."""
import concurrent.futures, datetime, hashlib, json, os, pathlib, time, requests
ROOT=pathlib.Path(os.environ.get('CIVICWATCH_CORPUS_ROOT',pathlib.Path(__file__).resolve().parents[2]/'datasets/claims-corpus'))
RAW=ROOT/'upstream'; RAW.mkdir(parents=True,exist_ok=True)
SESSION=requests.Session(); SESSION.headers['User-Agent']='CivicWatch academic corpus collection/1.0'
MANIFEST=[]
def fetch(source,name,url,role='data'):
 dest=RAW/source/name;dest.parent.mkdir(parents=True,exist_ok=True)
 entry=dict(source=source,file=str(dest.relative_to(ROOT)),url=url,role=role,retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
 try:
  if not dest.exists():
   for attempt in range(3):
    try:
     with SESSION.get(url,stream=True,timeout=(20,180)) as r:
      r.raise_for_status(); tmp=dest.with_suffix(dest.suffix+'.part')
      with tmp.open('wb') as f:
       for chunk in r.iter_content(1024*1024): f.write(chunk)
      tmp.replace(dest);break
    except Exception:
     if attempt==2:raise
     time.sleep(2)
  h=hashlib.sha256()
  with dest.open('rb') as f:
   for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
  entry.update(status='downloaded',bytes=dest.stat().st_size,sha256=h.hexdigest())
  # Preserve original retrieval provenance when an unchanged cached artifact is reused.
  if (ROOT/'collection_manifest.json').exists():
   for old in json.loads((ROOT/'collection_manifest.json').read_text()):
    if old.get('file')==entry['file'] and old.get('url')==url and old.get('sha256')==entry['sha256']:
     entry['retrieved_at']=old['retrieved_at'];break
 except Exception as e:entry.update(status='failed',error=str(e))
 MANIFEST.append(entry); print(source,name,entry['status'],entry.get('bytes',entry.get('error')),flush=True)
 return dest if entry['status']=='downloaded' else None

def github(repo,source,select):
 m=SESSION.get('https://api.github.com/repos/'+repo,timeout=30);m.raise_for_status();branch=m.json()['default_branch']
 c=SESSION.get('https://api.github.com/repos/'+repo+'/commits/'+branch,timeout=30);c.raise_for_status();sha=c.json()['sha']
 t=SESSION.get('https://api.github.com/repos/'+repo+'/git/trees/'+sha+'?recursive=1',timeout=30);t.raise_for_status()
 (RAW/source).mkdir(parents=True,exist_ok=True);(RAW/source/'revision.json').write_text(json.dumps(dict(repository=repo,commit=sha),indent=2))
 jobs=[]
 for x in t.json()['tree']:
  p=x['path']
  if x['type']=='blob' and (select(p) or p.lower() in ['readme.md','license','license.txt','license.md','data/datasheet.md']):
   jobs.append((source,p,'https://raw.githubusercontent.com/'+repo+'/'+sha+'/'+p,'documentation' if not select(p) else 'data'))
 return jobs

def main():
 jobs=[]
 for repo,source,pred in [
 ('idirlab/covid19data','idir',lambda p:p.startswith('fact_dataset/') and p.endswith('.xlsx')),
 ('MichSchli/AVeriTeC','averitec',lambda p:p in ['data/train.json','data/dev.json']),
 ('Gautamshahi/FakeCovid','fakecovid',lambda p:p=='data/FakeCovid_July2020.csv'),
 ('asaakyan/covidfact','covidfact',lambda p:p=='COVIDFACT_dataset.jsonl'),
 ('kinit-sk/medical-misinformation-dataset','monant_restricted',lambda p:p.startswith('sample_data/') and p.endswith('.csv'))]:
  try:jobs.extend(github(repo,source,pred))
  except Exception as e:MANIFEST.append(dict(source=source,status='failed',error=str(e)))
 jobs.extend([
 ('pubhealth','PUBHEALTH.zip','https://drive.usercontent.google.com/download?id=1eTtRs5cUlBP5dXsx-FTAlmXuB6JQi2qj&export=download','data'),
 ('pubhealth','README.md','https://raw.githubusercontent.com/neemakot/Health-Fact-Checking/master/README.md','documentation'),
 ('pubhealth','LICENSE','https://raw.githubusercontent.com/neemakot/Health-Fact-Checking/master/LICENSE','documentation'),
 ('averitec','LICENSE_CARD.md','https://huggingface.co/chenxwh/AVeriTeC/raw/main/README.md','documentation'),
 ('datacommons','claimreview.json','https://storage.googleapis.com/datacommons-feeds/factcheck/latest/data.json','data'),
 ('datacommons','download.html','https://www.datacommons.org/factcheck/download','documentation'),
 ('avaaz','anti_protest.html','https://secure.avaaz.org/campaign/en/anti_protest_disinformation/','reference'),
 ('politifact_jan6','roundup.html','https://www.politifact.com/article/2022/jan/04/jan-6-capitol-attack-year-debunking-false-narrativ/','reference'),
 ('factcheck_blm','archive.html','https://www.factcheck.org/issue/black-lives-matter/','reference'),
 ('claimskg','site.html','https://data.gesis.org/claimskg/site/','documentation'),
 ('factcheck_insights','access.html','https://www.factcheckinsights.org/download','documentation')])
 for source,rec,files in [('electionrumors2022','12019800',['rumors_table_to_release.csv']),('monant_restricted','5996864',[])]:
  try:
   r=SESSION.get('https://zenodo.org/api/records/'+rec,timeout=30);r.raise_for_status();meta=r.json();(RAW/source).mkdir(parents=True,exist_ok=True);(RAW/source/'record.json').write_text(json.dumps(meta,indent=2))
   for f in meta.get('files',[]):
    if f['key'] in files:jobs.append((source,f['key'],f['links']['self'],'data'))
  except Exception as e:MANIFEST.append(dict(source=source,status='failed',error=str(e)))
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
  list(ex.map(lambda x:fetch(*x),jobs))
 (ROOT/'collection_manifest.json').write_text(json.dumps(sorted(MANIFEST,key=lambda x:(x['source'],x.get('file',''))),indent=2)+'\n')
if __name__=='__main__':main()
