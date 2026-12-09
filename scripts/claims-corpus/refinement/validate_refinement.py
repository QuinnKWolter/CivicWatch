#!/usr/bin/env python3
"""Check refinement joins and the candidate/annotation boundary, using local evidence."""
import csv,json,pathlib,collections,hashlib
BASE=pathlib.Path(__file__).resolve().parents[3];ROOT=BASE/'datasets/claims-corpus';SHARE=ROOT/'refinement/handoff';LOCAL=ROOT/'refinement/local'
def rows(p):return list(csv.DictReader(p.open(newline='')))
def main():
 checks=[]
 def check(name,passed,detail):
  checks.append(dict(name=name,passed=bool(passed),detail=detail))
  if not passed:raise AssertionError(name+': '+str(detail))
 records={r['record_id']:r for r in map(json.loads,(ROOT/'release/records.jsonl').open())};summary=json.loads((SHARE/'post_scan_summary.json').read_text());posts={p['post_key']:p for p in map(json.loads,(LOCAL/'candidate_post_index.jsonl').open())}
 check('post_index_count',len(posts)==summary['distinct_candidate_post_keys'],len(posts));check('candidate_raw_row_counts',sum(p['raw_rows'] for p in posts.values())==summary['raw_family_candidate_rows'],summary['raw_family_candidate_rows'])
 for r in rows(SHARE/'family_prominence.csv'):
  ps=[p for p in posts.values() if r['family_id'] in p['families']]
  check('family_'+r['family_id'],len(ps)==int(r['distinct_post_keys']) and sum(len(p['family_raw_row_ids'][r['family_id']]) for p in ps)==int(r['raw_candidate_rows']) and sum(r['family_id'] in p['signal_families'] for p in ps)==int(r['sharper_signal_candidate_keys']),len(ps))
 audit=rows(SHARE/'claim_quality_audit.csv');check('quality_audit_complete',{r['record_id'] for r in audit}==set(records),len(audit))
 queue=rows(SHARE/'family_seed_review_queue.csv');check('reference_queue_foreign_keys',all(r['reference_record_id'] in records for r in queue),len(queue))
 for name in ['factcheck_relevance_examples.csv','applicability_review_queue.csv']:
  rs=rows(SHARE/name);check(name+'_foreign_keys',all(r['target_record_id'] in records and r['candidate_record_id'] in records for r in rs),len(rs))
 cases=rows(SHARE/'provisional_teaching_cases_IDS_ONLY.csv');check('teaching_cases_provisional',all(r['target_record_id'] in records and r['misinformation_role']=='not_assigned' and 'provisional' in r['annotation_status'] for r in cases),len(cases))
 sample=rows(SHARE/'tweet_review_sample_IDS_ONLY.csv');check('review_sample_unlabelled',len(sample)==summary['review_sample_rows'] and all(not r['claim_presence'] and not r['stance'] and not r['reference_record_id'] and r['post_key'] in posts for r in sample),len(sample))
 check('no_tweet_text_in_shared_samples',all(not ({'post_text','retrieval_text'}&set(rows(SHARE/name)[0])) for name in ['tweet_review_sample_IDS_ONLY.csv','residual_coverage_sample_IDS_ONLY.csv','provisional_teaching_cases_IDS_ONLY.csv']), 'Full stored tweet strings remain local')
 metadata=json.loads((SHARE/'scan_metadata.json').read_text());check('read_only_scan_recorded',metadata['read_only'] and 'public.posts' in metadata['sql'] and metadata['filter_scope'].startswith('All available'),metadata['started_at']);check('raw_export_hash',hashlib.sha256((LOCAL/'lexical_prefilter.csv').read_bytes()).hexdigest()==metadata['output_sha256'],'Export intact')
 residual=rows(SHARE/'residual_coverage_sample_IDS_ONLY.csv');check('residual_sample_unlabelled',len(residual)==400 and all(not r['contains_any_target_claim'] for r in residual),len(residual))
 report={'passed':all(c['passed'] for c in checks),'checks':checks,'interpretation':'Integrity and boundary checks only; not semantic precision, recall or truth validation.'};(SHARE/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print('Refinement checks passed',len(checks))
if __name__=='__main__':main()
