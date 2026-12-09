#!/usr/bin/env python3
"""Advisory record triage, reviewed examples and family-reference cards; not truth/stance automation."""
import pathlib,json,csv,re,collections,hashlib
BASE=pathlib.Path(__file__).resolve().parents[3];ROOT=BASE/'datasets/claims-corpus';OUT=ROOT/'refinement/handoff';OUT.mkdir(exist_ok=True)
FAMILIES=json.loads((pathlib.Path(__file__).parent/'families.json').read_text())
GOOD={
'r_30a2bf336c764329b9feea97':('Atomic causal assertion','Explicit vaccine type, outcome and population; verdict and publisher URL retained. Do not expand to every reproductive outcome.'),
'r_7d040edb4e9ac4a3713141b9':('Checkable election mechanism','Identifies voting technology and asserted switch direction. Preserve election/event context when matching.'),
'r_28dd03fae47ec3908bba455f':('Specific event assertion','Identifies a named person and a specific falsifiable allegation; not equivalent to every criticism of BLM.'),
'r_6b3785734cdb80909b3c1422':('Supported reference proposition','Contains explicit negation. Useful to demonstrate why truth assessment and a post’s stance are separate.'),
'r_e7adc7547bd0ca5d20c0d1e8':('Specific alleged evidence','States what a video allegedly proves. Match the video-evidence assertion separately from a generic chip claim.'),
'r_b92bc3d8048c3a76f819ba58':('Checkable attribution','Specific alleged policy position attributed to Biden. Not interchangeable with a tweet expressing its own policy preference.')}
BAD={
'r_d298d13139c13e4d0d4a6659':('Claim–review URL mismatch','Fauci/microchip assertion points to a Mike Parson business-reopening review. Retain provenance but reject this pair as applicable evidence.'),
'r_0e3c61c2e1ac68b596af94b3':('Incorrect upstream rating alignment','Endpoint TRUE contradicts the publisher’s rejection of the assertion. Quarantine, retain original value and consult the publisher; do not silently reverse all TRUE labels.'),
'r_2ac0cc016f7618e697186019':('Incorrect upstream rating alignment','Endpoint TRUE conflicts with the Full Fact page. Also a multi-claim review: verify the correct proposition/verdict pair.'),
'r_796d772eb98418eea24bf0dc':('Incorrect upstream rating alignment','Imported TRUE opposes the publisher’s explicit counterstatement. Broad universal wording also needs careful scope.'),
'r_71ccdbb78fb58f2c2fba7500':('Headline rather than assertion','Quest for a vaccine is a research headline, not one proposition suitable for matching tweets or assigning a true/false judgment.'),
'r_ff56475add28702b1c152995':('Article-body contamination','A long cruise/retirement anecdote landed in claim_text. Split/extract only with review; unrelated to the initial CivicWatch topics.'),
'r_bc44edefdb27e589e96332c6':('Geographic/context mismatch','Bihar campaign material is not automatically relevant to U.S. legislative election claims; shared election words are insufficient.'),
'r_045fae8ab5405e0580622c44':('Compound and non-English','Combines several different propositions in German. Translate with traceable review and split before use with English tweets.'),
'r_8b04e4aad6feb6a1f77e9931':('Review headline','A headline announcing fact-checking of bricks claims, not the assertion being checked.'),
'r_e6bc0e674bb7e9f96739cbb1':('Useful narrative, incomplete assessment','A clear proposition, but this source row is a report-level narrative without an individual mapped verdict. Follow the linked review.'),
'r_2c0dda97323bda5c1d1a6111':('Time-sensitive assertion','FDA approval status depends on product and date. An April 2021 assessment must not be applied indiscriminately to later tweets.')}
FACTCHECK_AUDIT=[
 {'record_id':'r_0e3c61c2e1ac68b596af94b3','claim_text':'Vaccines are poison.','endpoint_rating':'TRUE','publisher_url':'https://fullfact.org/health/vaccines-arent-poisonous/','finding':'Publisher rejects assertion; endpoint normalized value is unreliable.','action':'quarantine all ClaimsKG assessments pending publisher-level validation'},
 {'record_id':'r_2ac0cc016f7618e697186019','claim_text':'Covid-19 vaccines are gene therapy.','endpoint_rating':'TRUE','publisher_url':'https://fullfact.org/health/rfk-jr-covid-gene-therapy-us-supreme-court/','finding':'Publisher rejects assertion; correct claim/verdict alignment matters in a multi-claim article.','action':'quarantine'},
 {'record_id':'r_796d772eb98418eea24bf0dc','claim_text':'No vaccine has ever been proven safe.','endpoint_rating':'TRUE','publisher_url':'https://fullfact.org/health/kate-shemirani-childhood-vaccines/','finding':'Publisher explicitly counters universal assertion.','action':'quarantine'}]

def write_csv(p,rows):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
  for r in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()})
def main():
 records=[json.loads(l) for l in (ROOT/'release/records.jsonl').open()];languages={x['claim_id']:x for x in map(json.loads,(ROOT/'refinement/local/language_audit.jsonl').open())};audits=[];examples=[];byid={r['record_id']:r for r in records};family_cards=[]
 for r in records:
  t=r['claim_text'];lang=languages[r['claim_id']];flags=[]
  if 'verified_review_url_mismatch' in r['quality_flags']:flags.append('verified_review_url_mismatch')
  if r['dataset']=='claimskg':flags.append('quarantined_upstream_rating_and_language')
  if r['text_kind']!='assertion':flags.append('not_an_assertion_record')
  if t.endswith('?'):flags.append('question_form')
  if len(t)>500:flags.append('long_text_possible_article_or_compound')
  if len(re.findall(r'[.!?](?:\s|$)',t))>=3:flags.append('multiple_sentences_require_atomicity_review')
  if not r['review_url']:flags.append('missing_individual_review_url')
  if r['assessment']=='not_normalized':flags.append('assessment_not_usable_without_review')
  if not r['claim_date'] and not r['review_date']:flags.append('date_context_missing')
  if (r['claim_date'] or r['review_date'] or '')>'2025-01-04':flags.append('dated_after_civicwatch_corpus')
  if lang['language_guess'] not in ['en',None] and (lang['model_probability'] or 0)>=.9:flags.append('likely_non_english_review_needed')
  if r['language'] and lang['language_guess'] and r['language']!=lang['language_guess']:flags.append('language_metadata_disagrees_with_model')
  if re.search(r'\b(?:should|ought|must|support|oppose|want)\b',t,re.I):flags.append('policy_or_attribution_scope_review')
  if re.search(r'\b(?:this|that|these|those|it|he|she|they)\b',t,re.I):flags.append('context_dependent_reference_possible')
  if re.search(r'\b(?:all|every|never|always|no vaccine)\b',t,re.I):flags.append('universal_quantifier_preserve_scope')
  issues=set(flags);hard={'verified_review_url_mismatch','quarantined_upstream_rating_and_language','not_an_assertion_record','question_form','long_text_possible_article_or_compound','multiple_sentences_require_atomicity_review','assessment_not_usable_without_review','likely_non_english_review_needed'}
  tier='hold_or_extract' if issues&hard else 'review_context_first' if flags else 'priority_text_review'
  a=dict(record_id=r['record_id'],claim_id=r['claim_id'],dataset=r['dataset'],claim_text=t,assessment=r['assessment'],rating_original=r['rating_original'],review_url=r['review_url'],language_guess=lang['language_guess'],language_model_probability=lang['model_probability'],triage=tier,triage_flags=flags,metadata_fields_present=sum(bool(r[k]) for k in ['publisher','review_url','rating_original','claim_date','review_date']),needs_manual_review=True)
  audits.append(a)
 for rating,items in [('higher_quality_form',GOOD),('lower_quality_or_context_risk',BAD)]:
  for rid,(label,note) in items.items():
   r=byid[rid];examples.append(dict(example_class=rating,record_id=rid,claim_text=r['claim_text'],assessment=r['assessment'],rating_original=r['rating_original'],dataset=r['dataset'],review_url=r['review_url'],quality_dimension=label,analyst_reason=note,review_stage='assistant text/provenance triage, not independently adjudicated truth'))
 for f in FAMILIES:
  rx=[re.compile(p,re.I) for p in f['reference_patterns']];rs=[r for r in records if all(p.search(r['claim_text']) for p in rx)]
  # Suggested references are candidates for Werhner's applicability review, never auto-approved.
  ranked=sorted(rs,key=lambda r:(r['dataset']=='claimskg',r['assessment']=='not_normalized',not bool(r['review_url']),languages[r['claim_id']]['language_guess']!='en',(r['claim_date'] or r['review_date'] or '')>'2025-01-04',len(r['claim_text'])))
  selected=[];seen=set()
  for r in ranked:
   if r['claim_id'] in seen:continue
   seen.add(r['claim_id']);selected.append(r['record_id'])
   if len(selected)==8:break
  family_cards.append(dict(**f,reference_record_ids=selected,reference_match_status='candidate references only; applicability unreviewed',source_candidate_records=len(rs),source_exact_claim_groups=len({r['claim_id'] for r in rs}),checkworthiness_guidance='Identify one testable assertion; assess public consequence separately from truth, stance and observed activity. Preserve person, place, time, population and quantity.',review_owners={'seed_selection':'Quinn K. Wolter','factcheck_applicability':'Werhner Hager','post_stance':'Fran Hsu','post_claim_presence':'Allen Liu'}))
 write_csv(OUT/'claim_quality_audit.csv',audits);write_csv(OUT/'quality_examples.csv',examples);(OUT/'family_reference_cards.json').write_text(json.dumps(family_cards,indent=2,ensure_ascii=False)+'\n');(OUT/'publisher_rating_audit.json').write_text(json.dumps(FACTCHECK_AUDIT,indent=2)+'\n')
 for table in ['factcheck_relevance','post_presence_stance','importance_checkworthiness']:
  fields={'factcheck_relevance':['pair_id','target_record_id','target_assertion','candidate_record_id','candidate_review_url','candidate_reviewed_assertion','same_proposition','applicability','entity_match','time_match','place_match','polarity_relationship','reviewer','rationale'], 'post_presence_stance':['pair_id','post_id','post_text','target_record_id','presence','match_text_span','stance','quotation_or_retweet_context','needs_thread_or_media','reviewer','rationale'], 'importance_checkworthiness':['record_id','atomic_assertion','checkable','public_consequence','decision_relevance','verifiability','scope_complete','corpus_candidate_count','corpus_confirmed_presence_count','distinct_confirmed_authors','priority_rationale','reviewer']}[table]
  with (OUT/(table+'_template.csv')).open('w',newline='') as out:csv.writer(out).writerow(fields)
 report=dict(records_audited=len(records),exact_claims_language_audited=len(languages),triage_counts=dict(collections.Counter(a['triage'] for a in audits)),flag_counts=dict(collections.Counter(flag for a in audits for flag in a['triage_flags'])),quarantined_claimskg_records=sum(r['dataset']=='claimskg' for r in records),examples=len(examples),family_cards=len(family_cards),language_model='langdetect-1.0.9, seed=0. Probabilities are uncalibrated; advisory only.',interpretation='Automated structural/context triage for all records plus explicit reviewed examples; not an exhaustive human semantic adjudication.')
 (OUT/'claim_audit_summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
