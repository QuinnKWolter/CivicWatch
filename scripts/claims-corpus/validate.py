#!/usr/bin/env python3
"""Validate distributable corpus offline; no upstream data or dependencies needed."""
import argparse,collections,csv,datetime,hashlib,json,pathlib,sqlite3,sys

def load(p):
 with p.open(encoding='utf-8') as f:return [json.loads(line) for line in f if line.strip()]
def validate(root,write_report=False):
 checks=[]
 def check(name,condition,detail):
  checks.append(dict(name=name,passed=bool(condition),detail=detail))
  if not condition:print('FAIL',name,detail)
 records=load(root/'records.jsonl');claims=load(root/'claims.jsonl');evidence=load(root/'evidence.jsonl');stats=json.loads((root/'statistics.json').read_text());dictionary=json.loads((root/'data_dictionary.json').read_text())
 ri={r['record_id']:r for r in records};ci={c['claim_id']:c for c in claims};ei={e['evidence_id']:e for e in evidence}
 check('record_primary_keys',len(ri)==len(records),len(records));check('claim_primary_keys',len(ci)==len(claims),len(claims));check('evidence_primary_keys',len(ei)==len(evidence),len(evidence))
 for table,rows in [('claims',claims),('evidence',evidence)]:
  check(table+'_schema_complete',all(set(r)==set(dictionary[table]) for r in rows),'Every row matches documented columns')
 check('record_schema_complete',all(set(r)==set(dictionary['records']) for r in records),'Every record matches documented columns')
 type_errors=[]
 for r in records:
  for k,spec in dictionary['records'].items():
   v=r[k];t=spec['type'];nullable=t.endswith('?');t=t.rstrip('?');types={'string':str,'object':dict,'array[string]':list,'boolean':bool,'integer':int}
   if (v is None and nullable) or isinstance(v,types[t]):continue
   type_errors.append((r['record_id'],k,type(v).__name__))
 check('record_value_types',not type_errors,type_errors[:10])
 check('claim_foreign_keys',all(r['claim_id'] in ci for r in records),'records → claims')
 check('evidence_foreign_keys',all(e['record_id'] in ri for e in evidence),'evidence → records')
 check('evidence_bidirectional_links',all(all(e in ei and ei[e]['record_id']==r['record_id'] for e in r['evidence_ids']) for r in records) and all(e['evidence_id'] in ri[e['record_id']]['evidence_ids'] for e in evidence),'record evidence lists agree with evidence owner')
 grouped=collections.defaultdict(list)
 for r in records:grouped[r['claim_id']].append(r)
 check('exact_group_membership',all(set(c['record_ids'])=={r['record_id'] for r in grouped[c['claim_id']]} and c['record_count']==len(grouped[c['claim_id']]) and c['review_count']==len({r['review_group_id'] for r in grouped[c['claim_id']]}) for c in claims),'Counts, membership and review-identity grouping')
 check('claimskg_assessments_quarantined',all(r['assessment']=='not_normalized' and not r['seed_candidate'] and r['language'] is None for r in records if r['dataset']=='claimskg'),'Verified source-level alignment problems prevent seed promotion')
 check('known_bad_review_pair_quarantined',all(not r['seed_candidate'] and 'verified_review_url_mismatch' in r['quality_flags'] for r in records if r['record_id']=='r_d298d13139c13e4d0d4a6659'),'Fauci/microchip → business-reopening review mismatch')
 check('restricted_sources_excluded',not any(r['dataset'] in ['covidfact','monant_restricted'] or r['distribution_tier']=='local_only' for r in records),'No restricted or unclear-license data rows in release')
 check('no_fabricated_stance',all(r['stance'] is None and r['claim_presence'] is None and r['needs_manual_review'] is True and r['claim_origin']=='observed' for r in records),'No post labels or generated counterclaims exported')
 check('seed_screen',all(not r['seed_candidate'] or (r['text_kind']=='assertion' and r['review_url'] and r['assessment'] not in ['not_normalized','satire'] and len(r['claim_text'])>=15 and not r['claim_text'].endswith('?')) for r in records),'Candidate criteria are internally consistent')
 check('complete_dates',all(v is None or datetime.date.fromisoformat(v)<=datetime.date(2026,11,10) for r in records for v in [r['claim_date'],r['review_date']]),'No manufactured future dates')
 for view,count in stats.get('focused_views',{}).items():
  check('focused_view_'+view,len(load(root/'views'/(view+'.jsonl')))==count,count)
 for name,rows,key in [('records',records,'record_id'),('claims',claims,'claim_id'),('evidence',evidence,'evidence_id')]:
  with (root/(name+'.csv')).open(encoding='utf-8',newline='') as f:csvdata=list(csv.DictReader(f))
  check(name+'_csv_matches_jsonl',len(csvdata)==len(rows) and all(a[key]==b[key] for a,b in zip(csvdata,rows)),len(rows))
  for a,b in zip(csvdata,rows):
   for k,v in b.items():
    if isinstance(v,(list,dict)) and json.loads(a[k])!=v:raise AssertionError('Nested CSV value mismatch')
 for topic,count in stats['by_topic'].items():
  view=load(root/'topics'/(topic+'.jsonl'));check('topic_'+topic,len(view)==count and all(topic in x['topics'] for x in view),len(view))
 hist=load(root/'views/civicwatch_2020_2021.jsonl');check('historical_view',len(hist)==stats['historical_view_records'] and all('2020-01-01'<=(r['claim_date'] or r['review_date'] or '')<='2021-12-31' for r in hist),len(hist))
 check('statistics_counts',len(records)==stats['distributed_records'] and len(claims)==stats['unique_exact_claims'] and len(evidence)==stats['evidence_rows'] and sum(r['seed_candidate'] for r in records)==stats['seed_candidate_records'],'Summary counts agree with payload')
 with (root/'seed_candidates.csv').open(newline='') as f:seeds=list(csv.DictReader(f))
 check('seed_csv_membership',{r['record_id'] for r in seeds}=={r['record_id'] for r in records if r['seed_candidate']},len(seeds))
 sources=set()
 with (root/'sources.csv').open(newline='') as f:sources={r['dataset'] for r in csv.DictReader(f)}
 check('source_foreign_keys',all(r['dataset'] in sources for r in records),'Every dataset documented')
 if (root/'corpus.sqlite').exists():
  con=sqlite3.connect('file:'+str((root/'corpus.sqlite').resolve())+'?mode=ro',uri=True)
  check('sqlite_integrity',con.execute('PRAGMA integrity_check').fetchone()[0]=='ok','SQLite integrity_check')
  check('sqlite_foreign_keys',not con.execute('PRAGMA foreign_key_check').fetchall(),'SQLite foreign_key_check')
  check('sqlite_fts_count',con.execute('SELECT count(*) FROM claim_search').fetchone()[0]==len(claims),'FTS index agrees with claim catalog')
  check('sqlite_counts',con.execute('select count(*) from records').fetchone()[0]==len(records) and con.execute('select count(*) from claims').fetchone()[0]==len(claims) and con.execute('select count(*) from evidence').fetchone()[0]==len(evidence),'SQLite tables agree with exports');con.close()
 if (root/'CHECKSUMS.sha256').exists() and not write_report:
  bad=[]
  for line in (root/'CHECKSUMS.sha256').read_text().splitlines():
   expected,relative=line.split('  ',1);p=root/relative
   if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:bad.append(relative)
  check('payload_checksums',not bad,bad or 'All packaged payload hashes match')
 report=dict(schema_version='1.0.0',passed=all(c['passed'] for c in checks),checks=checks,counts={'records':len(records),'claims':len(claims),'evidence':len(evidence)},claims_with_assessment_disagreement=sum(c['assessment_disagreement'] for c in claims))
 if write_report:(root/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'passed':report['passed'],'checks':len(checks),'counts':report['counts']},indent=2));return report['passed']
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--release',type=pathlib.Path,required=True);p.add_argument('--write-report',action='store_true');a=p.parse_args();sys.exit(0 if validate(a.release,a.write_report) else 1)
