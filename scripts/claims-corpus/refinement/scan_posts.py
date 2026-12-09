#!/usr/bin/env python3
"""One read-only full-table lexical candidate pass. Does not classify truth, presence or stance."""
import os,pathlib,subprocess,urllib.parse,json,datetime,fcntl
BASE=pathlib.Path(__file__).resolve().parents[3];OUT=BASE/'datasets/claims-corpus/refinement/local';OUT.mkdir(parents=True,exist_ok=True)
# This prefilter is deliberately broader than the family rules. Python later checks family predicates.
ANCHOR=r'micro.?chip|nano.?chip|tracking chip|fertil|sterili|pregnan|miscarri|autis|vaers|ivermectin|bleach|disinfectant|dominion|smartmatic|suitcase|dead|deceased|ray epps|federal agent|soros|paid protest|protestjobs|brick|floyd|defund|carbon dioxide|hypoxi|hypercapn|oxygen|machine|\mfbi\M|national guard|nationalguard|antifa|\mblm\M|black lives matter|\mdna\M|genetic code|gene therap|vaccin|mail.?in|absentee|mail ballot'
def pg_env():
 vals={}
 for line in (BASE/'.env').read_text().splitlines():
  if '=' in line and not line.lstrip().startswith('#'):
   k,v=line.split('=',1);vals[k.strip()]=v.strip().strip('\"\'')
 u=urllib.parse.urlsplit(os.environ.get('DATABASE_URL',vals.get('DATABASE_URL','postgres://postgres@localhost:55432/civicwatch_explore')))
 e=dict(os.environ,PGHOST=u.hostname or 'localhost',PGPORT=str(u.port or 5432),PGDATABASE=u.path.lstrip('/'),PGUSER=urllib.parse.unquote(u.username or 'postgres'),PGAPPNAME='civicwatch_claim_refinement',PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=900000 -c max_parallel_workers_per_gather=4')
 if u.password:e['PGPASSWORD']=urllib.parse.unquote(u.password)
 return e

def main():
 lock=(OUT/'scan.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 sql="COPY (SELECT id::text,tweet_id,lid,created_at::text,text,like_count,retweet_count,reply_count,quote_count,topic,count_misinfo,misinfo_score FROM public.posts WHERE text ~* '"+ANCHOR.replace("'","''")+"') TO STDOUT WITH (FORMAT CSV,HEADER TRUE,ENCODING 'UTF8')"
 start=datetime.datetime.now(datetime.timezone.utc).isoformat();dest=OUT/'lexical_prefilter.csv';tmp=dest.with_suffix(f'.csv.{os.getpid()}.part')
 with tmp.open('w') as f:
  p=subprocess.run(['psql','-X','-q','-v','ON_ERROR_STOP=1','-c',sql],env=pg_env(),stdout=f,stderr=subprocess.PIPE,text=True)
 (OUT/'scan_stderr.log').write_text(p.stderr);p.check_returncode();tmp.replace(dest)
 (OUT/'scan_metadata.json').write_text(json.dumps(dict(started_at=start,finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),read_only=True,table='public.posts',prefilter_regex=ANCHOR,filter_scope='All available raw rows; no topic/date/stance prefilter.',output_bytes=dest.stat().st_size,sql=sql,limitations='Lexical discovery only. No assertion matching, stance, truth or reach inference. Full raw table scanned, but semantic recall is not established.'),indent=2)+'\n');print('Candidate CSV bytes',dest.stat().st_size)
if __name__=='__main__':main()
