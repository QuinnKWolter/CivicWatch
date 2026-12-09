#!/usr/bin/env python3
"""Summarize lexical discovery separately from verified assertion/stance labels."""
import csv,json,pathlib,re,hashlib,collections,datetime,sqlite3
from text import normalize as normalize_text, signals
BASE=pathlib.Path(__file__).resolve().parents[3];ROOT=BASE/'datasets/claims-corpus/refinement';LOCAL=ROOT/'local';OUT=ROOT/'handoff';OUT.mkdir(exist_ok=True);csv.field_size_limit(16*1024*1024)
FAMILIES=json.loads((pathlib.Path(__file__).parent/'families.json').read_text())
RX={f['family_id']:([re.compile(p,re.I|re.S) for p in f.get('all_patterns',[])],[re.compile(p,re.I|re.S) for p in f.get('any_patterns',[])]) for f in FAMILIES}
def matched(text):
 return [k for k,(a,b) in RX.items() if all(p.search(text) for p in a) and (not b or any(p.search(text) for p in b))]
def norm(t):return re.sub(r'\s+',' ',t).strip().casefold()
def h(t):return hashlib.sha256(t.encode()).hexdigest()
def num(x):
 try:return max(0,int(x))
 except (TypeError,ValueError):return 0

def main():
 posts={};raw_by_family=collections.Counter();cache={};prefilter_rows=0;any_rows=0
 for row in csv.DictReader((LOCAL/'lexical_prefilter.csv').open(newline='')):
  prefilter_rows+=1;text=row['text'];retrieval_text,normalization_notes=normalize_text(text);th=h(norm(text));fam=cache.get(th)
  if fam is None:fam=matched(retrieval_text);cache[th]=fam
  if not fam:continue
  any_rows+=1;raw_by_family.update(fam)
  tid=row['tweet_id'];key='tweet:'+tid if re.fullmatch(r'\d{8,25}',tid or '') else 'fallback:'+h(row['lid']+'|'+row['created_at']+'|'+norm(text))[:24]
  if key not in posts:
   posts[key]=dict(post_key=key,tweet_id=tid or None,lid=row['lid'],lids={row['lid']},created_at=row['created_at'],text=text,families=set(fam),raw_rows=0,text_variants={th},like_count=0,retweet_count=0,reply_count=0,quote_count=0,legacy_misinfo_values=set(),legacy_score_values=set(),missing_identity=not bool(tid),has_truncation_marker=False,normalization_notes=set(),signal_families=set(),raw_row_ids=set(),family_raw_row_ids={},variant_texts={})
  p=posts[key];p['raw_rows']+=1;p['families'].update(fam);p['lids'].add(row['lid']);p['text_variants'].add(th);p['raw_row_ids'].add(row['id']);p['variant_texts'][th]=text
  for fid in fam:p['family_raw_row_ids'].setdefault(fid,set()).add(row['id'])
  if len(text)>len(p['text']):p['text']=text
  p['has_truncation_marker']|=retrieval_text.rstrip().endswith(('…','...'));p['normalization_notes'].update(normalization_notes);p['signal_families'].update(fid for fid in fam if signals(fid,retrieval_text))
  for k in ['like_count','retweet_count','reply_count','quote_count']:p[k]=max(p[k],num(row[k]))
  p['legacy_misinfo_values'].add(row['count_misinfo'] or 'NULL');p['legacy_score_values'].add(row['misinfo_score'] or 'NULL')
 print('Prefilter rows',prefilter_rows,'family rows',any_rows,'distinct keys',len(posts),flush=True)
 groups={f['family_id']:[] for f in FAMILIES}
 for p in posts.values():
  for k in p['families']:groups[k].append(p)
 metrics=[];samples=[]
 for f in FAMILIES:
  fid=f['family_id'];ps=groups[fid];dates=[p['created_at'] for p in ps if p['created_at']];authors={a for p in ps for a in p['lids']};months=collections.Counter(d[:7] for d in dates)
  metrics.append(dict(family_id=fid,label=f['label'],raw_candidate_rows=raw_by_family[fid],distinct_post_keys=len(ps),sharper_signal_candidate_keys=sum(fid in p['signal_families'] for p in ps),distinct_numeric_tweet_ids=sum(not p['missing_identity'] for p in ps),fallback_post_keys=sum(p['missing_identity'] for p in ps),distinct_author_ids=len(authors),distinct_text_variants=len({t for p in ps for t in p['text_variants']}),first_candidate_date=min(dates) if dates else None,last_candidate_date=max(dates) if dates else None,active_months=len(months),peak_month=months.most_common(1)[0][0] if months else None,peak_month_candidates=months.most_common(1)[0][1] if months else 0,max_observed_like_counter=max([p['like_count'] for p in ps],default=0),max_observed_retweet_counter=max([p['retweet_count'] for p in ps],default=0),question_marker_candidates=sum('?' in p['text'] for p in ps),negation_marker_candidates=sum(bool(re.search(r"\b(?:not|never|false|debunk|hoax|myth|misinformation|no evidence|doesn't|don't|isn't)\b",p['text'],re.I)) for p in ps),retweet_prefix_candidates=sum(bool(re.match(r'^RT @',p['text'])) for p in ps),possible_truncated_candidates=sum(p['has_truncation_marker'] for p in ps),attribution_conflict_candidates=sum(len(p['lids'])>1 for p in ps),scope='Lexical family candidates only, NOT confirmed claim occurrences or misinformation.'))
  chosen={}
  def take(pool,n,reason):
   for p in pool[:n]:chosen.setdefault(p['post_key'],{'p':p,'reasons':[]})['reasons'].append(reason)
  take(sorted(ps,key=lambda p:h(fid+p['post_key'])),12,'deterministic_random')
  take(sorted([p for p in ps if fid in p['signal_families']],key=lambda p:h(fid+p['post_key'])),6,'sharper_signal_candidate')
  take(sorted(ps,key=lambda p:-(p['like_count']+p['retweet_count'])),5,'high_observed_engagement')
  take(sorted(ps,key=lambda p:p['created_at']),2,'early');take(sorted(ps,key=lambda p:p['created_at'],reverse=True),2,'late')
  take([p for p in sorted(ps,key=lambda p:h(p['post_key'])) if re.search(r'\bnot\b|\bfalse\b|debunk|misinformation',p['text'],re.I)],4,'negation_or_correction_marker')
  take([p for p in sorted(ps,key=lambda p:h(p['post_key'])) if '?' in p['text']],3,'question_marker')
  take([p for p in sorted(ps,key=lambda p:h(p['post_key'])) if re.match(r'^RT @',p['text'])],3,'retweet_prefix')
  for v in chosen.values():
   p=v['p'];samples.append(dict(review_id='sample_'+h(fid+p['post_key'])[:20],family_id=fid,post_key=p['post_key'],tweet_id=p['tweet_id'],lid=p['lid'],date=p['created_at'],source_raw_row_ids=';'.join(sorted(p['raw_row_ids'])),family_matching_raw_row_ids=';'.join(sorted(p['family_raw_row_ids'][fid])),post_text=p['text'],retrieval_text=normalize_text(p['text'])[0],normalization_notes=';'.join(sorted(p['normalization_notes'])),sharper_signal=fid in p['signal_families'],like_count=p['like_count'],retweet_count=p['retweet_count'],sample_reasons=';'.join(v['reasons']),reference_record_id='',claim_presence='',match_text_span='',stance='',factcheck_relevance='',checkworthiness='',context_issues='',reviewer='',notes=''))
 def write(p,rows):
  with p.open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 monthly=[]
 for fid,ps in groups.items():
  for month in sorted({p['created_at'][:7] for p in ps}):
   subset=[p for p in ps if p['created_at'].startswith(month)];monthly.append(dict(family_id=fid,month=month,distinct_candidate_post_keys=len(subset),distinct_author_ids=len({a for p in subset for a in p['lids']}),sharper_signal_candidate_keys=sum(fid in p['signal_families'] for p in subset)))
 write(OUT/'monthly_family_candidates.csv',monthly)
 historical=[]
 for fid,ps in groups.items():
  subset=[p for p in ps if '2020-01-01'<=p['created_at']<='2021-12-31'];historical.append(dict(family_id=fid,distinct_candidate_post_keys=len(subset),distinct_author_ids=len({a for p in subset for a in p['lids']}),sharper_signal_candidate_keys=sum(fid in p['signal_families'] for p in subset)))
 write(OUT/'family_candidates_2020_2021.csv',historical)
 metrics.sort(key=lambda x:-x['distinct_post_keys']);write(OUT/'family_prominence.csv',metrics);write(LOCAL/'tweet_review_sample_WITH_TEXT.csv',samples)
 write(OUT/'tweet_review_sample_IDS_ONLY.csv',[{k:v for k,v in x.items() if k not in ['post_text','retrieval_text']} for x in samples])
 with (LOCAL/'candidate_post_index.jsonl').open('w') as out:
  for p in posts.values():out.write(json.dumps({k:sorted(v) if isinstance(v,set) else {fk:sorted(fv) for fk,fv in v.items()} if k=='family_raw_row_ids' else v for k,v in p.items()},ensure_ascii=False)+'\n')
 legacy=collections.Counter(v for p in posts.values() for v in p['legacy_misinfo_values']);scores=collections.Counter(v for p in posts.values() for v in p['legacy_score_values'])
 report=dict(raw_rows_scanned=22177134,canonical_map_rows_reference=6720114,raw_rows_missing_tweet_id=733666,distinct_nonnull_tweet_ids_in_database=5986430,corpus_start='2020-01-01',corpus_end='2025-01-04',raw_prefilter_rows=prefilter_rows,raw_family_candidate_rows=any_rows,distinct_candidate_post_keys=len(posts),fallback_identity_keys=sum(p['missing_identity'] for p in posts.values()),attribution_conflict_keys=sum(len(p['lids'])>1 for p in posts.values()),review_sample_rows=len(samples),unique_sample_posts=len({x['post_key'] for x in samples}),legacy_misinfo_value_counts=dict(legacy),legacy_misinfo_inconsistent_post_keys=sum(len(p['legacy_misinfo_values'])>1 for p in posts.values()),legacy_nonzero_misinfo_post_keys=sum(any(v not in ['0','NULL'] for v in p['legacy_misinfo_values']) for p in posts.values()),normalization_note_post_keys=dict(collections.Counter(note for p in posts.values() for note in p['normalization_notes'])),possible_truncated_post_keys=sum(p['has_truncation_marker'] for p in posts.values()),legacy_score_nonnull_post_keys=sum(p['legacy_score_values']!={'NULL'} for p in posts.values()),legacy_score_top_values=scores.most_common(8),deduplication='Numeric tweet_id globally; missing/invalid ID falls back to author+date+normalized text. Variants union family hits; counters use per-post maxima. IDs with multiple author assignments are flagged, not adjudicated.',interpretation='Full raw table scanned against the documented prefilter; family rules produce candidates only. Semantic recall/precision and actual propagation are NOT established.')
 (OUT/'post_scan_summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));print('Top families',[(r['family_id'],r['distinct_post_keys']) for r in metrics[:8]])
if __name__=='__main__':main()
