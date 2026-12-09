#!/usr/bin/env python3
"""Build the user-facing refinement brief and small actionable review queues."""
import csv,json,pathlib,shutil,hashlib,collections,itertools,re
BASE=pathlib.Path(__file__).resolve().parents[3];ROOT=BASE/'datasets/claims-corpus';OUT=ROOT/'refinement/handoff';LOCAL=ROOT/'refinement/local'
def write(p,rows):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
 stats=json.loads((OUT/'post_scan_summary.json').read_text());audit=json.loads((OUT/'claim_audit_summary.json').read_text());families=json.loads((OUT/'family_reference_cards.json').read_text());metrics=list(csv.DictReader((OUT/'family_prominence.csv').open()));byfamily={r['family_id']:r for r in metrics};records={r['record_id']:r for r in map(json.loads,(ROOT/'release/records.jsonl').open())};quality={r['record_id']:r for r in csv.DictReader((OUT/'claim_quality_audit.csv').open())}
 queue=[]
 for f in families:
  for rid in f['reference_record_ids']:
   r=records[rid];q=quality[rid];m=byfamily[f['family_id']];queue.append(dict(family_id=f['family_id'],reference_record_id=rid,claim_id=r['claim_id'],claim_text=r['claim_text'],source_assessment=r['assessment'],review_url=r['review_url'],source=r['dataset'],triage=q['triage'],triage_flags=q['triage_flags'],family_discovery_candidate_keys=m['distinct_post_keys'],count_scope='FAMILY retrieval workload, not occurrences of this exact claim',applicability_status='unreviewed',approved_seed='',canonical_assertion='',required_scope='',reviewer='',notes=''))
 write(OUT/'family_seed_review_queue.csv',queue)
 pairs=[]
 for family in families:
  refs=[records[rid] for rid in family['reference_record_ids']]
  candidates=[]
  for a,b in itertools.combinations(refs,2):
   ta=set(re.findall(r'[a-z]+',a['claim_text'].lower()));tb=set(re.findall(r'[a-z]+',b['claim_text'].lower()));score=len(ta&tb)/max(1,len(ta|tb));candidates.append((score,a,b))
  selected=sorted(candidates,key=lambda x:-x[0])[:3]+sorted(candidates,key=lambda x:x[0])[:2];seen=set()
  for score,a,b in selected:
   key=a['record_id']+'|'+b['record_id']
   if key in seen:continue
   seen.add(key);pairs.append(dict(pair_id='app_'+hashlib.sha256(key.encode()).hexdigest()[:20],family_id=family['family_id'],target_record_id=a['record_id'],target_assertion=a['claim_text'],candidate_record_id=b['record_id'],candidate_reviewed_assertion=b['claim_text'],candidate_review_url=b['review_url'],lexical_jaccard=round(score,4),construction='Within-family reference pairs, not actual Google query outputs',applicability='',polarity_relationship='',scope_mismatch='',reviewer='',rationale=''))
 if pairs:write(OUT/'applicability_review_queue.csv',pairs)
 with (OUT/'approved_seed_registry_template.csv').open('w',newline='') as f:csv.writer(f).writerow(['seed_id','family_id','source_record_ids','canonical_assertion','polarity','person_entity_scope','time_scope','place_scope','population_scope','quantity_scope','applicable_factcheck_url','applicability_status','source_assessment','approved_assessment','aliases','include_patterns','exclusions_and_near_misses','checkworthiness_rationale','priority_rationale','reviewer','approval_status'])
 evidence_issue=json.loads((pathlib.Path(__file__).parent/'verified_issues.json').read_text());(OUT/'verified_issues.json').write_text(json.dumps(evidence_issue,indent=2)+'\n')
 for p in ['families.json','text.py']:shutil.copy2(pathlib.Path(__file__).parent/p,OUT/p)
 scan=json.loads((LOCAL/'scan_metadata.json').read_text());scan['output_sha256']=hashlib.sha256((LOCAL/'lexical_prefilter.csv').read_bytes()).hexdigest();(LOCAL/'scan_metadata.json').write_text(json.dumps(scan,indent=2)+'\n');(OUT/'scan_metadata.json').write_text(json.dumps(scan,indent=2)+'\n')
 table='\n'.join('| '+r['label']+' | '+f"{int(r['distinct_post_keys']):,}"+' | '+r['sharper_signal_candidate_keys']+' | '+r['distinct_author_ids']+' |' for r in metrics)
 report=f'''# CivicWatch claim refinement and retrieval readiness

This is an audit of the reference corpus plus a **read-only full-table lexical discovery pass** against CivicWatch. It is not an exhaustive human review, a complete semantic search for every reference claim, or a measurement of misinformation prevalence.

## Most consequential findings

1. **Upstream assessment errors are real.** ClaimsKG emits a categorical TRUE alongside a narrative verdict for assertions Full Fact explicitly rejects. Three publisher comparisons were checked: vaccines-as-poison, COVID-vaccines-as-gene-therapy, and no-vaccine-ever-proven-safe. All {audit['quarantined_claimskg_records']:,} ClaimsKG record assessments and language tags are now quarantined; original values remain traceable. We do not infer that every ClaimsKG record is wrong, and we do not flip TRUE to FALSE automatically. This supersedes the original 1.0 seed-screen output.
2. **Applicable evidence cannot be assumed from a URL.** IDIR record r_d298d13139c13e4d0d4a6659 asserts that Fauci wants Americans microchipped, but links to a Mike Parson business-reopening fact-check. This specific pair is quarantined and supplied as a relevance-review example.
3. **Word overlap is especially unsafe for this corpus.** Deadlines triggered the first dead-voter substring rule; Dominion often names the utility or an unrelated account; people wishing Floyd were alive do not assert that his death was staged. Corrected word boundaries and a sharper-signal tier are recorded, while broader candidate material remains local.
4. **Stance and truth must remain separate.** The post supporting the reference assertion “Vaccines do not cause autism” supports an assessed-supported proposition; it is not therefore propagating misinformation. Quoting or retweeting a debunk does not automatically establish the outer author's stance.
5. **The text itself needs quality controls.** HTML entities, literal Unicode tags and legacy control characters occur in the stored posts. Original text is retained. Retrieval decodes HTML/valid Unicode tags; uncertain control characters are flagged, not guessed away. Truncated posts and linked media may require additional context.

## Reference-corpus audit

All {audit['records_audited']:,} records received structural/context triage; all {audit['exact_claims_language_audited']:,} exact-text groups received deterministic language inference. This is **advisory model/heuristic triage**, not gold semantic labels. Model language probabilities are not calibrated.

| Triage | Records | Interpretation |
|---|---:|---|
| Priority text review | {audit['triage_counts']['priority_text_review']:,} | Fewer detected structural/context issues; still not accepted seeds |
| Context review first | {audit['triage_counts']['review_context_first']:,} | Missing context, date/scope or other limitations |
| Hold/extract/review | {audit['triage_counts']['hold_or_extract']:,} | Quarantine, unknown assessment, non-assertion, language or atomicity issue |

`quality_examples.csv` includes {audit['examples']} explicit examples, distinguishing quality of form from quality of evidence and relevance to CivicWatch. A concise causal assertion can be a good matching target even when the assertion is false; an authoritative article can be a poor seed if its headline is not an assertion. Known errors are documented in `verified_issues.json` and `publisher_rating_audit.json`.

The source-derived verdict is not an independent truth adjudication. Global, non-English and post-2025 material remains in the reference corpus for discovery, with flags rather than silent deletion. A later fact-check may help identify a recurring earlier narrative but cannot be treated as evidence available to an earlier speaker.

## Actual CivicWatch discovery scope

- Stored rows scanned: **{stats['raw_rows_scanned']:,}**.
- Date range of source data: **{stats['corpus_start']}–{stats['corpus_end']}**.
- Distinct non-null numeric tweet IDs in the database: **{stats['distinct_nonnull_tweet_ids_in_database']:,}**.
- Raw rows without tweet IDs: **{stats['raw_rows_missing_tweet_id']:,}**.
- Existing canonical-map rows: **{stats['canonical_map_rows_reference']:,}**, a different grouping that includes author and missing-ID behavior.
- Broad prefilter exported **{stats['raw_prefilter_rows']:,}** raw rows; refined family rules selected **{stats['raw_family_candidate_rows']:,}** raw rows representing **{stats['distinct_candidate_post_keys']:,}** candidate identities.
- **{stats['fallback_identity_keys']:,}** candidate identities use an author/date/text fallback instead of a numeric tweet ID.

No corpus topic/date/stance restriction was applied before the lexical scan. The exact SQL, timing and file hash are in `scan_metadata.json`. PostgreSQL transactions were read-only. A full-table scan means every available text row was considered by these predicates; it does **not** mean every paraphrase, implicit reference, image, linked article or contextual assertion has been found. Only the 21 pilot families are covered by this discovery pass.

## Prominence indicators and their limits

These counts help size review work and identify activity patterns. They do not identify who spread a false claim. Family definitions differ in breadth and their counts overlap; do not sum them or directly rank them as misinformation prevalence.

| Discovery family | Distinct candidate post keys | Sharper-signal candidates | Distinct source author IDs |
|---|---:|---:|---:|
{table}

Sharper signals are a second lexical screen, **not confirmed positives**. For example, a pet vaccination/microchip notice can satisfy a chip rule, and a counterfactual can satisfy an alive rule. `family_prominence.csv` exposes questions, correction/negation markers, retweet prefixes, truncation, time spans and candidate breadth. `monthly_family_candidates.csv` and `family_candidates_2020_2021.csv` support temporal review without mixing all years.

Counters are stored snapshots, not reach. Duplicate rows use per-identity maxima. Even across different retweet IDs, counters may refer to the same original content; additive engagement or retweet sums would be misleading. The handoff therefore reports maxima, not an audience estimate. The meaning and capture date of counters need verification before any exposure analysis.

Existing `misinfo_score` is null for every discovery candidate. `count_misinfo` is sparse and can disagree across duplicate rows. Neither is treated as ground truth or used to exclude tweets. The legacy field catalog also documents their sparsity; it is not evidence that zero means true or non-misleading.

## Checkworthiness, importance and stance: distinct decisions

| Dimension | Question | Suitable evidence |
|---|---|---|
| Presence | Does this post discuss the exact approved assertion? | Text span, paraphrase, entities, qualifiers and surrounding context |
| Applicability | Does this fact-check address that assertion? | Publisher's reviewed claim and its scope, not shared keywords |
| Stance | Does the author support, refute, merely report, or leave the assertion ambiguous? | Voice/quotation, negation, sarcasm, retweet and thread context |
| Checkworthiness | Is there a testable factual assertion whose assessment matters? | Atomicity, verifiability, public decision relevance and potential consequence |
| Corpus prominence | How much identified activity concerns it in this dataset? | Deduplicated confirmed occurrences, distinct authors, dates and known sampling coverage |
| Harm/importance | Why prioritize checking it? | Potential public-health, election-administration or civil-rights consequence plus observed activity—not an arbitrary truth score |

Stored counters can include original-post engagement copied into retweet representations. They must not be interpreted as independent audiences.

No automated composite importance score is provided. That would hide disagreements and turn lexical activity into an unsupported prevalence claim. Use the review forms to record rationale and keep each dimension visible.

## A workable next iteration

1. **Quinn K. Wolter: approve a small assertion registry.** Start with `family_seed_review_queue.csv` ({len(queue)} candidate reference rows across 21 families), not the entire corpus. Select precise assertions and record entity, population, place, time, quantity and polarity. One broad family may contain many different assertions.
2. **Werhner Hager: verify applicability first.** Use the real mismatch and related-but-different pairs in `factcheck_relevance_examples.csv`. Open the publisher's claim/verdict sections, especially multi-claim pages. Keep relevant/irrelevant/uncertain and polarity relationship separate.
3. **Allen Liu: adjudicate presence and spans.** Work through the local text-bearing stratified sample and residual/near-miss samples. Mark truncated or context-dependent cases uncertain. A topical tweet is not necessarily an occurrence of a particular assertion.
4. **Fran Hsu: label stance against the exact reference assertion.** Separate author stance from the stance of quoted/retweeted text. Supports-reference does not mean spreads-misinformation if the reference is supported or negated. Keep sarcasm and missing context unresolved rather than forcing labels.
5. Double-label an overlapping batch, resolve disagreements, freeze a held-out set and document an abstention policy. The 22 assistant-reviewed tweet teaching cases and eight relevance pairs are **provisional teaching material**, not gold labels or a representative evaluation sample.

Good initial bounded work: Georgia suitcase ballots (specific event, manageable candidate workload); vaccine fertility claims (high consequence but population/outcome distinctions); and protest-brick/staged-death narratives (small sharper pools but many instructive near misses). Dominion requires entity disambiguation first. Generic defund-the-police language is predominantly a broad policy/attribution family and must not become a misinformation label by itself.

## Designing a careful high-recall sweep

After approving assertions, run the **union** of literal/alias retrieval, sparse retrieval (BM25 or equivalent), and semantic retrieval across unique stored text variants. Retain negated, quoted and corrective language during retrieval. Expand entities, hashtags, spelling variants, URLs and common paraphrases with reviewed examples. Do not filter on legacy misinformation scores, sentiment, party, topic classifier or inferred stance.

Track each retriever, assertion version, source post ID and matched span. Distinguish exact duplicates from separate retweets and preserve all associated raw IDs. Recheck residuals outside the candidate pool and samples just below semantic thresholds. Add discovered misses to alias tests while keeping the held-out evaluation set isolated. Estimate recall only against human-adjudicated samples with a defensible sampling design; an unlabelled residual sample provides no recall estimate.

The supplied 400 residual cases comprise exploratory outside-prefilter and near-miss samples. Their ID/duplicate sampling limitations are documented in `residual_sampling.json`; they are not a probability sample of unique tweets. Claims supported only by images, links, deleted context or truncated text require hydration/OCR/context collection where available, or an explicit unavailable/uncertain status. Until then, promise coverage of the recorded text and documented search methods—not guaranteed ALL semantic occurrences.

## Files and distribution

- `claim_quality_audit.csv`: per-record advisory triage, language inference and issues.
- `applicability_review_queue.csv`: unlabelled within-family reference pairs for Werhner; constructed pairs are not actual Google retrieval logs.
- `quality_examples.csv`: higher-quality form and lower-quality/context/evidence examples.
- `family_reference_cards.json`, `family_seed_review_queue.csv`: candidate references and scope warnings for the 21 families.
- `family_prominence.csv`, monthly and historical CSVs: lexical activity, not misinformation totals.
- `tweet_review_sample_IDS_ONLY.csv`: 618 stratified review cases linked to local text-bearing copies.
- `residual_coverage_sample_IDS_ONLY.csv`: 400 exploratory coverage cases.
- `provisional_teaching_cases_IDS_ONLY.csv`, `factcheck_relevance_examples.csv`: explicitly provisional teaching pairs.
- Templates: approved seed registry, applicability, presence/stance, and checkworthiness/importance.

Local review CSVs preserve original text separately from retrieval-normalized text, source raw row IDs and family-specific matching row IDs. The longest display variant is a convenience, not proof that other variants agree; consult the retained raw variants when needed.

Full stored tweet texts and local search indices remain under `refinement/local/`. Shareable handoff files carry tweet IDs and claim references, not a republished full-tweet corpus. The underlying claim-corpus source terms still apply. Use corrected corpus release **1.1**, not the superseded 1.0 archive.
'''
 (OUT/'REFINEMENT_REPORT.md').write_text(report)
 (OUT/'README.md').write_text('''# Start here: refinement handoff

Read REFINEMENT_REPORT.md first. Then use family_seed_review_queue.csv and family_reference_cards.json to approve specific assertions. Route applicability pairs to Werhner Hager, post presence to Allen Liu, and author stance to Fran Hsu. Keep public consequence/checkworthiness separate from observed activity and truth.

All labels in teaching examples are assistant-provisional and require team adjudication. Topic/family counts are lexical candidates, not misinformation counts. Source-label contradictions and a concrete claim/review mismatch were found; use corrected claim-corpus release 1.1.

Tweet text is intentionally local. On the source machine, use ../local/tweet_review_sample_WITH_TEXT.csv, ../local/provisional_teaching_cases_WITH_TEXT.csv and ../local/residual_coverage_sample_WITH_TEXT.csv. Shareable files here supply IDs for teammates with authorized access to the source corpus.
''')
 print('Review queue rows',len(queue),'handoff report written')
if __name__=='__main__':main()
