#!/usr/bin/env python3
"""Advisory, deterministic language inference; never overwrites source text or evidence."""
import pathlib,json,concurrent.futures,sys
sys.path.insert(0,'/tmp/civicwatch-refinement-deps')
from langdetect import detect_langs,DetectorFactory
DetectorFactory.seed=0
BASE=pathlib.Path(__file__).resolve().parents[3];ROOT=BASE/'datasets/claims-corpus'
def classify(row):
 cid,text=row
 try:
  values=detect_langs(text);top=values[0];return {'claim_id':cid,'language_guess':top.lang,'model_probability':round(top.prob,6),'method':'langdetect-1.0.9 seed=0; advisory, uncalibrated'}
 except Exception:return {'claim_id':cid,'language_guess':None,'model_probability':None,'method':'langdetect_unavailable_or_insufficient_text'}
def main():
 data={}
 for line in (ROOT/'release/claims.jsonl').open():
  x=json.loads(line);data[x['claim_id']]=x['claim_text']
 dest=ROOT/'refinement/local/language_audit.jsonl';dest.parent.mkdir(parents=True,exist_ok=True)
 with dest.open('w') as out,concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
  for i,x in enumerate(pool.map(classify,data.items(),chunksize=40),1):
   out.write(json.dumps(x)+'\n')
   if i%3000==0:print('Language audit',i,flush=True)
 print('Language groups',len(data))
if __name__=='__main__':main()
