#!/usr/bin/env python3
"""Explicit assistant-reviewed teaching cases. Provisional, not gold labels or measured precision."""
import pathlib,json,csv
from text import normalize
BASE=pathlib.Path(__file__).resolve().parents[3];ROOT=BASE/'datasets/claims-corpus';OUT=ROOT/'refinement/handoff';LOCAL=ROOT/'refinement/local'
# Tweet ID, target reference record, presence, author stance relative to the reference assertion, reason.
CASES=[
('1265711398740426752','r_841a06f1800f4d7c11bc8060','present','refutes_reference','Reports and mocks the microchip narrative; does not endorse it. The separate 44% poll assertion needs separate evidence.'),
('1341613060168044544','r_841a06f1800f4d7c11bc8060','present','uncertain','Apparently humorous microchip wording; sarcasm is not safely resolved from this short text alone.'),
('1542967097596190720','r_841a06f1800f4d7c11bc8060','absent','not_applicable','Rabies vaccination and pet microchipping are genuine separate services; human COVID vaccine-chip assertion is absent.'),
('1402704495096778752','r_841a06f1800f4d7c11bc8060','absent','not_applicable','On the right track is a progress idiom, not a tracking-chip assertion.'),
('1438503215016800256','r_30a2bf336c764329b9feea97','uncertain','refutes_reference','Explicitly rejects vaccine infertility generally, but target is male-specific; exact population applicability still needs review.'),
('1354879028906356736','r_30a2bf336c764329b9feea97','uncertain','refutes_reference','Explicitly says no evidence of fertility impact; male-specific target scope is not stated.'),
('1857446346774499600','r_6b3785734cdb80909b3c1422','present','supports_reference','Supports the reference assertion that vaccines do NOT cause autism. Supporting a supported proposition is not misinformation propagation.'),
('1380937629395513344','r_6b3785734cdb80909b3c1422','present','uncertain','Discusses a bill and challenges another person’s beliefs. Contains both polarities and a rhetorical question; distinguish voices.'),
('1387524414581923840','r_6b3785734cdb80909b3c1422','present','uncertain','Embedded retweeted text supports the negative causal proposition; source author endorsement is not guaranteed by an uncommented/truncated retweet.'),
('1380937629395513344','r_30a2bf336c764329b9feea97','absent','not_applicable','Autism and infertility are different outcomes even though both concern vaccination.'),
('1304132937189916672','r_4f47437a96481b7b95b301fe','absent','not_applicable','Voting deadlines contain the substring dead; no deceased-voter assertion is made.'),
('1357017263002447872','r_4f47437a96481b7b95b301fe','absent','not_applicable','A party being politically dead is a metaphor, not a claim about deceased registrations in Detroit.'),
('1456985107106078720','r_7d040edb4e9ac4a3713141b9','absent','not_applicable','Dominion is the energy utility in this text, not the voting-system vendor.'),
('1645988017306312704','r_7d040edb4e9ac4a3713141b9','uncertain','uncertain','A retweet about the Fox/Dominion defamation case does not itself state which alleged voting mechanism is being discussed. Need context.'),
('1397322601618284544','r_28dd03fae47ec3908bba455f','absent','not_applicable','Counterfactual wish that Floyd were alive; does not assert a staged death.'),
('1268605953647263744','r_28dd03fae47ec3908bba455f','present','refutes_reference','Explicitly disagrees with the staged-death allegation and calls it misguided.'),
('1269697522567544832','r_28dd03fae47ec3908bba455f','present','uncertain','Reports that other people shared a hoax narrative. Reporting/critical headline is not direct endorsement; read linked story if needed.'),
('1374808537071636480','r_0bd32937d37331c274c6cf3a','absent','not_applicable','The FBI seeks people who instigated violence; this does not say FBI operatives organized the attack.'),
('1266761097635180544','r_7ba94fcc262be33b908e429f','present','supports_reference','Own-post assertion describes paid protesters and ready pallets of bricks; both allegations require separate applicability checks. Provisional reading, not an accusation or adjudicated truth finding.'),
('1267171456875507712','r_7ba94fcc262be33b908e429f','present','uncertain','Embedded retweet asserts bricks were delivered to arm rioters; outer-author stance and missing remainder remain uncertain.'),
('1334938118303178752','r_b5cbb1939337cd5c2929e39e','present','uncertain','Embedded retweet explicitly debunks suspicious suitcase ballots; outer-author stance and truncated context remain uncertain.'),
('1334623239222538240','r_b5cbb1939337cd5c2929e39e','present','uncertain','Raises competing possibilities about the Georgia video and asks for explanation. Questions and insinuation need careful adjudication rather than forced support/refutation.')]
PAIRS=[
('r_d298d13139c13e4d0d4a6659','r_5d09ee627b2ef363ad1319d3','irrelevant','Verified publisher page reviews Missouri business reopening, not Fauci or microchips.'),
('r_7d040edb4e9ac4a3713141b9','r_4d80fcf631a08081c7881019','irrelevant','Vote switching and the status of defamation lawsuits are different assertions about the same company.'),
('r_0bd32937d37331c274c6cf3a','r_51f47b2af61690e493c2864b','irrelevant','Alleged FBI instigation is not the duration of the FBI investigation.'),
('r_30a2bf336c764329b9feea97','r_afde7934817295d7acda0a8c','irrelevant','Different vaccine and different asserted mechanism; vaccine/infertility keywords alone do not establish applicability.'),
('r_28dd03fae47ec3908bba455f','r_a8cc946bcfcfeb188639733e','relevant_to_death_subclaim','Same staged-death allegation; second record also mentions arrest. Check the relevant subclaim rather than inheriting all context.'),
('r_a05beee8297eee3da33a3e42','r_54cf82795fcfffd283a84dae','same_assertion_metadata_only','Identical assertion from overlapping datasets. This does not establish independent corroboration or current review-URL validity.'),
('r_841a06f1800f4d7c11bc8060','r_bcef47569405aae207c292ef','same_assertion_metadata_only','Identical assertion from overlapping datasets; useful positive text pair, not two independent checks.'),
('r_e7adc7547bd0ca5d20c0d1e8','r_2c01654350d71d0a1df38369','likely_relevant_needs_video_context','Both concern magnet videos offered as proof of vaccine microchips. Identity of the media and the exact asserted inference still require checking.')]
def write(p,rows):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
 refs={r['record_id']:r for r in map(json.loads,(ROOT/'release/records.jsonl').open())};wanted={c[0] for c in CASES};posts={}
 for r in csv.DictReader((LOCAL/'lexical_prefilter.csv').open(newline='')):
  if r['tweet_id'] in wanted and (r['tweet_id'] not in posts or len(r['text'])>len(posts[r['tweet_id']]['text'])):posts[r['tweet_id']]=r
 rows=[]
 for i,(tid,rid,presence,stance,why) in enumerate(CASES,1):
  p=posts[tid];ref=refs[rid];rows.append(dict(case_id=f'case_{i:03}',tweet_id=tid,post_text=p['text'],retrieval_text=normalize(p['text'])[0],target_record_id=rid,target_assertion=ref['claim_text'],source_assessment=ref['assessment'],source_review_url=ref['review_url'],provisional_presence=presence,provisional_author_stance=stance,provisional_rationale=why,annotation_status='assistant_provisional_requires_team_adjudication',misinformation_role='not_assigned'))
 write(LOCAL/'provisional_teaching_cases_WITH_TEXT.csv',rows);write(OUT/'provisional_teaching_cases_IDS_ONLY.csv',[{k:v for k,v in r.items() if k not in ['post_text','retrieval_text']} for r in rows])
 pairs=[]
 for i,(target,candidate,label,reason) in enumerate(PAIRS,1):
  a,b=refs[target],refs[candidate];pairs.append(dict(pair_id=f'relevance_{i:03}',target_record_id=target,target_assertion=a['claim_text'],candidate_record_id=candidate,candidate_reviewed_assertion=b['claim_text'],candidate_url=b['review_url'],provisional_applicability=label,rationale=reason,annotation_status='assistant_provisional_requires_Werhner_Hager_review'))
 write(OUT/'factcheck_relevance_examples.csv',pairs);print('Provisional tweet examples',len(rows),'relevance examples',len(pairs))
if __name__=='__main__':main()
