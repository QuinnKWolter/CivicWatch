#!/usr/bin/env python3
import csv,json,pathlib,sqlite3
from normalize import OUT

def main():
 p=OUT/'corpus.sqlite'
 if p.exists():p.unlink()
 con=sqlite3.connect(p);con.execute('PRAGMA foreign_keys=ON');dictionary=json.loads((OUT/'data_dictionary.json').read_text())
 def encode(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')) if isinstance(v,(dict,list)) else v
 for name,primary in [('claims','claim_id'),('records','record_id'),('evidence','evidence_id')]:
  fields=dictionary[name];defs=[]
  for k,v in fields.items():
   typ='INTEGER' if v['type'] in ['integer','boolean'] else 'TEXT';defs.append('"'+k+'" '+typ+(' PRIMARY KEY' if k==primary else ''))
  if name=='records':defs.append('FOREIGN KEY(claim_id) REFERENCES claims(claim_id)')
  if name=='evidence':defs.append('FOREIGN KEY(record_id) REFERENCES records(record_id)')
  con.execute('CREATE TABLE '+name+' ('+','.join(defs)+')')
  def values(line):
   row=json.loads(line);return [encode(row[k]) for k in fields]
  with (OUT/(name+'.jsonl')).open() as f:
   con.executemany('INSERT INTO '+name+' ('+','.join('"'+k+'"' for k in fields)+') VALUES ('+','.join('?' for _ in fields)+')',(values(line) for line in f))
 con.execute('CREATE INDEX records_claim ON records(claim_id)');con.execute('CREATE INDEX records_source ON records(dataset)');con.execute('CREATE INDEX records_review_group ON records(review_group_id)');con.execute('CREATE INDEX evidence_record ON evidence(record_id)')
 for topic in ['covid_vaccine_health','election_jan6','blm_civil_rights']:
  con.execute(f"CREATE VIEW {topic} AS SELECT r.* FROM records r WHERE EXISTS (SELECT 1 FROM json_each(r.topics) WHERE value='{topic}')")
 con.execute("CREATE VIEW civicwatch_2020_2021 AS SELECT * FROM records WHERE coalesce(claim_date,review_date) BETWEEN '2020-01-01' AND '2021-12-31'")
 con.execute('CREATE VIRTUAL TABLE claim_search USING fts5(claim_id UNINDEXED,claim_text)');con.execute('INSERT INTO claim_search SELECT claim_id,claim_text FROM claims');con.commit();con.execute('VACUUM');con.close();print('SQLite bytes',p.stat().st_size)
if __name__=='__main__':main()
