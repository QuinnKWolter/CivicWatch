#!/usr/bin/env python3
"""Create a small, referentially complete teaching sample from corrected release 1.1."""
import csv,json,pathlib,shutil,zipfile,hashlib,collections
BASE=pathlib.Path(__file__).resolve().parents[2];ROOT=BASE/'datasets/claims-corpus';RELEASE=ROOT/'release';OUT=ROOT/'sampler';OUT.mkdir(exist_ok=True)
TARGETS=['r_30a2bf336c764329b9feea97','r_7d040edb4e9ac4a3713141b9','r_28dd03fae47ec3908bba455f','r_6b3785734cdb80909b3c1422','r_0e3c61c2e1ac68b596af94b3','r_841a06f1800f4d7c11bc8060','r_86185542ea740efac3f09f7d','r_874b2af1b6d58fe42bd043cd']
def load(p):return [json.loads(l) for l in p.open()]
def write(name,rs):
 with (OUT/(name+'.jsonl')).open('w') as f:
  for r in rs:f.write(json.dumps(r,ensure_ascii=False)+'\n')
 with (OUT/(name+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader()
  for r in rs:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else str(v).lower() if isinstance(v,bool) else v for k,v in r.items()})
def main():
 full=load(RELEASE/'records.jsonl');byid={r['record_id']:r for r in full};cids={byid[i]['claim_id'] for i in TARGETS};records=[r for r in full if r['claim_id'] in cids];rids={r['record_id'] for r in records};claims=[r for r in load(RELEASE/'claims.jsonl') if r['claim_id'] in cids];evidence=[e for e in load(RELEASE/'evidence.jsonl') if e['record_id'] in rids]
 write('records',records);write('claims',claims);write('evidence',evidence)
 preview=[{k:byid[i][k] for k in ['record_id','claim_id','dataset','claim_text','text_kind','rating_original','assessment','publisher','review_url','claim_date','review_date','seed_candidate','needs_manual_review']} for i in TARGETS];write('START_HERE_preview',preview)
 q=byid['r_0e3c61c2e1ac68b596af94b3'];a=byid['r_874b2af1b6d58fe42bd043cd'];first=next(e for e in evidence if e['record_id']==a['record_id'])
 (OUT/'worked_record.json').write_text(json.dumps(byid[TARGETS[0]],indent=2,ensure_ascii=False)+'\n');(OUT/'worked_evidence_join.json').write_text(json.dumps({'record':a,'one_linked_evidence_row':first},indent=2,ensure_ascii=False)+'\n');(OUT/'worked_quarantine.json').write_text(json.dumps(q,indent=2,ensure_ascii=False)+'\n')
 cases=list(csv.DictReader((ROOT/'refinement/handoff/provisional_teaching_cases_IDS_ONLY.csv').open()));cases=[c for c in cases if c['target_record_id'] in rids][:4]
 if cases:write('provisional_post_cases_IDS_ONLY',cases)
 synthetic=[dict(example_id='illustrative_01',synthetic=True,reference_record_id='r_6b3785734cdb80909b3c1422',reference_assertion='Vaccines do not cause autism',illustrative_post_text='Vaccines do not cause autism.',presence='present',stance_to_reference='supports_reference',misinformation_role='not_assigned',status='Illustrative sentence only; not a real tweet, training example or gold label'),dict(example_id='illustrative_02',synthetic=True,reference_record_id='r_6b3785734cdb80909b3c1422',reference_assertion='Vaccines do not cause autism',illustrative_post_text='Vaccines cause autism.',presence='present',stance_to_reference='refutes_reference',misinformation_role='not_assigned',status='Illustrative sentence only; opposite polarity demonstrates stance conventions')];write('ILLUSTRATIVE_NOT_TRAINING',synthetic)
 for name in ['DATA_DICTIONARY.md','data_dictionary.json','record.schema.json','SOURCES.md']:shutil.copy2(RELEASE/name,OUT/name)
 shutil.copytree(RELEASE/'licenses',OUT/'licenses',dirs_exist_ok=True);shutil.copytree(RELEASE/'source_material/idir',OUT/'source_material/idir',dirs_exist_ok=True)
 source_rows=list(csv.DictReader((RELEASE/'sources.csv').open()));source_rows=[r for r in source_rows if r['dataset'] in {x['dataset'] for x in records}]
 for r in source_rows:r['full_corpus_records']=r.pop('records');r['sampler_records']=sum(x['dataset']==r['dataset'] for x in records)
 write('sources',source_rows)
 description=f'''# CivicWatch corpus sampler: explain it in five minutes

This is a **small real-data sample of corrected corpus release 1.1**, not a random sample or an estimate of topic prevalence. It includes {len(records)} original source records, {len(claims)} exact-text claim groups and {len(evidence)} evidence/reference rows. All members of each selected exact-text group are included, so joins work within this folder.

## Suggested walkthrough

1. Open **START_HERE_preview.csv**. Its eight selected examples cover COVID/vaccines, election misinformation, BLM/civil rights, a supported negative proposition, a quarantined rating, duplicate sources and richer evidence.
2. Open **worked_record.json**. Read one complete row from source claim to publisher assessment and provenance.
3. Open **worked_evidence_join.json**. Follow a record's evidence_ids to a question/answer and its evidence URL.
4. Open **worked_quarantine.json**. Show how an unreliable imported TRUE value remains visible while assessment is not_normalized and seed_candidate is false.
5. Use **ILLUSTRATIVE_NOT_TRAINING.csv** to explain polarity. These two sentences are explicitly synthetic teaching illustrations, never actual tweet observations or gold data.

## The three principal tables

| Table | One row means | Key / relationship |
|---|---|---|
| records | One source's claim/review entry | record_id; claim_id groups exact text; evidence_ids links evidence |
| claims | An exact-normalized-text group | claim_id; record_ids lists all contributing records |
| evidence | A source reference, summary or evidence answer | evidence_id; record_id identifies its owning record |

Two records may repeat a claim because different datasets include it. That does not make two independent fact-checks. review_group_id helps identify copies of the same reviewed claim/URL. Paraphrases are **not** automatically merged.

## Fields to explain first

| Field | Plain-language meaning |
|---|---|
| claim_text | The assertion being considered; quoting it does not endorse it |
| text_kind | Whether the entry is an assertion, narrative, fact statement or headline |
| rating_original | What the source supplied, unchanged apart from basic cleaning |
| assessment | Our conservative normalization of the source label—not independent truth verification |
| rating_mapping | How the label was mapped, or why it was quarantined |
| publisher / review_url | Who reviewed it and where to inspect applicability |
| claim_date / review_date | When the claim appeared versus when it was reviewed; different dates |
| dataset / source_locator | Which dataset and exact source position produced the row |
| quality_flags / context | Missing information, uncertainties and source-specific details |
| seed_candidate | Passed a mechanical screen; **not** an approved claim or validated match |
| needs_manual_review | Always true in this collection |
| stance / claim_presence | Null in the reference corpus; teammates must assess actual post–claim pairs |
| license / distribution_tier | Source-specific sharing conditions; retain attribution |

Null means missing or unestablished, not false. An empty evidence_ids list means no separate evidence rows were supplied; a review URL may still exist. A missing language value does not prove the text is non-English.

## Formats

- CSV is convenient for spreadsheets. Import IDs as **text**; do not let a spreadsheet round large tweet IDs. Arrays and objects are JSON inside quoted CSV cells. Missing scalars are blank; booleans are lowercase true/false.
- JSONL is authoritative: one complete JSON object per line, with native arrays, objects, booleans and null values.
- The worked JSON files are pretty-printed demonstrations of actual records, not another dataset schema.
- The full release also provides searchable SQLite. This small sampler omits it to keep the package simple.

## Why truth, presence, stance and importance are different

A source may assess “Vaccines do not cause autism” as supported. A post affirming that sentence supports the reference proposition. It is not therefore spreading misinformation. A post opposing it has the opposite stance to that exact proposition. Do not erase the word “not” or substitute a positive claim without documenting the change.

provisional_post_cases_IDS_ONLY files supply real tweet IDs and explicitly provisional assistant annotations, where those reference assertions are sampled here. Full tweet texts stay in the local review workspace. The separate illustrative file is fabricated for explanation and must never be merged into real-data evaluation.

Checkworthiness asks whether there is a testable factual assertion worth checking. Importance may involve potential consequences and confirmed corpus activity. Neither follows simply from the source rating or the number of keyword hits. Candidate retrieval counts are not verified claim or misinformation counts.

## Sharing and limitations

Keep sources.csv, SOURCES.md and licenses/ with the sample. SOURCES.md and the comprehensive dictionary describe the **full collection**; their full-corpus counts are not sampler counts. sources.csv supplies both counts for the selected sources. The combined source-specific academic/research conditions still apply; no blanket license supersedes them. Small original IDIR workbooks are included to retain its declared source materials.

ClaimsKG label/language alignment is quarantined in release 1.1. The sampler is for explaining the schema and review workflow, not certifying every fact-check or accepting every claim as a seed. See DATA_DICTIONARY.md for every core field and context detail.
'''
 (OUT/'README.md').write_text(description)
 assert {i for c in claims for i in c['record_ids']}==rids
 assert all(e['record_id'] in rids for e in evidence)
 assert all(eid in {e['evidence_id'] for e in evidence} for r in records for eid in r['evidence_ids'])
 (OUT/'sampler_manifest.json').write_text(json.dumps({'source_release':'1.1','records':len(records),'exact_claim_groups':len(claims),'evidence_rows':len(evidence),'preview_rows':len(preview),'referential_integrity':'passed','selection':'Purposive teaching sample; not representative','synthetic_files':['ILLUSTRATIVE_NOT_TRAINING.csv','ILLUSTRATIVE_NOT_TRAINING.jsonl']},indent=2)+'\n')
 with (OUT/'CHECKSUMS.sha256').open('w') as f:
  for p in sorted(OUT.rglob('*')):
   if p.is_file() and p.name!='CHECKSUMS.sha256':f.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(OUT))+'\n')
 artifact=ROOT/'artifacts/civicwatch-corpus-sampler-v1.1.zip'
 with zipfile.ZipFile(artifact,'w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(OUT.rglob('*')):
   if p.is_file():z.write(p,'civicwatch-corpus-sampler-v1.1/'+str(p.relative_to(OUT)))
 with zipfile.ZipFile(artifact) as z:assert z.testzip() is None
 artifact.with_suffix('.zip.sha256').write_text(hashlib.sha256(artifact.read_bytes()).hexdigest()+'  '+artifact.name+'\n')
 print(json.dumps({'archive':str(artifact),'bytes':artifact.stat().st_size,'records':len(records),'claims':len(claims),'evidence':len(evidence)},indent=2))
if __name__=='__main__':main()
