#!/usr/bin/env python3
"""Build release documentation, source inventory, machine-readable dictionary, and schema."""
import csv,hashlib,json,pathlib,shutil,datetime,collections
from normalize import ROOT,OUT,RAW,SOURCE_RULES,PATTERNS
S=json.loads((OUT/'statistics.json').read_text())
FIELDS={
'record_id':('string','Stable within the pinned source snapshot: r_ plus first 24 hex characters of SHA-256(dataset|source_locator). Primary key.'),
'review_group_id':('string','Review identity aid: hash of normalized claim text plus review URL with tracking removed and archive wrapper unwrapped. Rows without review URLs get their own key. Cross-source copies of the same review are not independent evidence.'),
'claim_id':('string','Exact-text group key: c_ plus 24 hex SHA-256 characters of NFKC/casefold/quote-normalized, whitespace-collapsed claim text. Negations and punctuation are retained. Not a semantic cluster.'),
'dataset':('string','Source identifier; joins sources.csv. Not the publisher of the fact-check.'),
'source_record_id':('string?','Upstream identifier where present. Not necessarily unique across source splits; use record_id as primary key.'),
'source_locator':('string','Workbook/sheet/row, CSV row, JSON index/path, JSONL line, or SPARQL binding index within immutable source artifact.'),
'source_file':('string?','Relative local raw artifact path; archive members use !member notation. Raw artifacts generally stay local. Resolve download URL and hash through provenance/upstream_manifest.json.'),
'split':('string?','Original train/dev/test split where supplied. Cross-dataset duplicates are NOT removed across splits; regroup before model evaluation.'),
'claim_text':('string','Source assertion, narrative, or headline, normalized only for HTML entities, Unicode NFC and whitespace. Not rewritten into a canonical proposition. Inspect text_kind.'),
'text_kind':('string','assertion | fact_statement | rumor_narrative | review_headline. Headlines may describe a debunk rather than state the false proposition. Never silently substitute one for the other.'),
'claim_origin':('string','observed | generated_counterclaim. Observed means collected by the source, not validated by us; excludes automatic generation where identified. Generated records are local only in this release.'),
'language':('string?','Language of claim_text when explicitly declared or documented by an English-only dataset. null means unestablished. No automatic translation or language classifier was run.'),
'language_basis':('string?','source_metadata | rdf_literal_language | upstream_rdf_language_unverified | dataset_documentation | source_claim_text_english | not_declared_for_claim_text_article_language_in_context. FakeCovid article language does not establish the language of its translated claim title.'),
'topics':('array[string]','Zero or more of covid_vaccine_health, election_jan6, blm_civil_rights. Release records have at least one. Topic views overlap; their counts must not be added.'),
 'topic_matches':('object','Map topic ID to matched text terms, dataset_scope or curated_source_context. Exact patterns in normalization_rules.json. Candidate retrieval tags, not gold annotations.'),
'claim_date':('string?','ISO YYYY-MM-DD date the claim was made, only if source supplied a parseable complete date. Never replaced by a retrieval date.'),
'claim_date_raw':('string?','Original claim-date value after basic text cleaning. Retained if parsing fails.'),
'review_date':('string?','ISO YYYY-MM-DD publication date of the review/assessment, where source semantics identify it as such. Not proof of claim date.'),
'review_date_raw':('string?','Original review-date value, including malformed or incomplete strings.'),
'claimant':('string?','Person, organization, account description or platform alleged by the source to have made the claim. Does not imply endorsement by a CivicWatch legislator.'),
'publisher':('string?','Fact-checking outlet when declared. Some reference-only pages use their hostname. IDIR source filename is a fallback. Unavailable outlet identities are not guessed from URLs.'),
'review_title':('string?','Title of the reviewing article, separately from claim_text. Usually missing in ClaimReview feed records.'),
'review_url':('string?','URL identifying a review or dataset reference narrative; may be an archived URL. Not guaranteed reachable. PUBHEALTH free-form citations are not misrepresented as its review URL.'),
'original_claim_url':('string?','Original appearance URL when explicitly supplied. Different from the fact-check/evidence URLs.'),
'rating_original':('string?','Source wording of the verdict; boolean source cells become true/false. No numeric scale conversion is performed.'),
'assessment':('string','supported | mostly_supported | refuted | mostly_refuted | mixed | misleading | unsubstantiated | insufficient_evidence | satire | not_normalized. Source-asserted assessment, not our independent verification.'),
'rating_mapping':('string','exact_label_lookup_v1 | not_mapped | quarantined_claimskg_rating | quarantined_verified_review_mismatch. ClaimsKG categorical labels are quarantined after publisher-verdict contradictions were verified; original values remain available. Case-insensitive exact phrase lookup only; unknown/free-text and foreign-language ratings are retained without inferred translation.'),
'explanation':('string?','Upstream explanation/justification/summary. Not generated. Full source article bodies, scraped navigation and raw posts are omitted.'),
'evidence_ids':('array[string]','Foreign keys into evidence.jsonl/csv. Empty when no separate evidence supplied. A supporting or linked reference is not a post-to-claim annotation.'),
'context':('object','Dataset-specific useful fields. See source-context dictionary below. No full article bodies or profile images.'),
'quality_flags':('array[string]','Observable limitations: verified_review_url_mismatch, upstream_rating_alignment_unverified, upstream_language_tag_unverified, missing_rating, unmapped_rating, missing_review_url, missing_claim_date, unparsed_or_imprecise_claim_date, unparsed_or_imprecise_review_date, question_form, very_short_text, not_observed_assertion, not_for_redistribution, source_url_not_separately_identified, claim_wording_requires_review, narrative_not_individual_verdict, report_narrative_not_individual_verdict, no_structured_claimreview, headline_not_claim, copyright_reference_metadata_only. Multiple may apply.'),
'license':('string','Source-specific license declaration or reference-only copyright status; not a new blanket license. Details and copies in SOURCES.md and licenses/.'),
'distribution_tier':('string','shareable | noncommercial | reference_only | local_only. local_only never appears in distributable records. The combined archive is for noncommercial academic/research use with source-specific terms preserved.'),
'stance':('string?','Reserved for supports_reference, refutes_reference, neutral, uncertain or not_applicable relative to the exact referenced assertion. Misinformation propagation/debunking is a separate downstream interpretation conditional on a validated assessment and applicability. Always null here: a claim verdict is not post stance.'),
'claim_presence':('string?','Reserved for claim-to-post presence annotation. Always null: no legislative posts were matched by this collection.'),
'needs_manual_review':('boolean','Always true. Source errors, topic false positives, context dependence and duplicate/paraphrase review remain possible.'),
'seed_candidate':('boolean','Mechanical screening flag: topical observed assertion, recognized non-satire assessment, review URL, >=15 characters and not question-form. Not acceptance, truth certification, relevance validation or an endorsement label.'),
'collected_at':('string','ISO UTC timestamp from collection manifest, used consistently throughout this normalized build. Per-artifact retrieval times in upstream manifest are authoritative.')}
CLAIMS={
'claim_id':('string','Group primary key; joins records.claim_id.'),'claim_text':('string','First source spelling encountered for this exact-normalized-text group; no source is selected as truth authority.'),'topics':('array[string]','Union of source record topic tags.'),'record_count':('integer','Number of source records retained in this group.'),'review_count':('integer','Distinct review_group_id values; URL-less records each count separately. Not a count of independent verified evidence documents.'),'record_ids':('array[string]','Member record primary keys.'),'datasets':('array[string]','Distinct contributing dataset IDs.'),'assessments':('array[string]','Distinct mapped source assessments; excludes not_normalized.'),'assessment_disagreement':('boolean','More than one distinct mapped category. A review aid, not necessarily a genuine contradiction: source scope and category granularity can differ.'),'seed_candidate':('boolean','At least one source record meets mechanical seed screening.'),'needs_manual_review':('boolean','Always true.')}
EV={
'evidence_id':('string','Primary key; e_ plus SHA-256 prefix of record_id and evidence position.'),'record_id':('string','Foreign key to source record.'),'kind':('string','question_answer | source_reference | upstream_summary_or_detail | source_citation | linked_fact_check | related_coverage. Local-only retrieved_sentence_unlinked is excluded.'),'text':('string?','Original evidence/answer/summary text, when supplied; null for URL-only references.'),'question':('string?','AVeriTeC evidence question, otherwise null.'),'source_url':('string?','Evidence document or review URL. Evidence URL is not necessarily review_url.'),'metadata':('object','AVeriTeC: answer_type, source_medium, cached_source_url, boolean_explanation and any other source answer fields. Other adapters generally {}.')}
ANNOT={
'annotation_id':('string','Your stable annotation identifier.'),'post_id':('string','Original post identifier; keep as text to preserve large tweet IDs.'),'post_text':('string','Post being assessed; preserve wording and negation.'),'post_url':('string?','Original post URL.'),'record_id':('string','Reference claim record key from records.jsonl.'),'claim_presence':('string','present | absent | uncertain; separate from stance and truth.'),'match_text_span':('string?','Exact excerpt supporting the match decision.'),'stance':('string','supports_reference | refutes_reference | neutral | uncertain | not_applicable. Preserve polarity of the reference assertion; supports_reference is not automatically spreading misinformation.'),'factcheck_applicability':('string?','relevant | irrelevant | uncertain; checked separately before any truth/role interpretation.'),'misinformation_role':('string?','Leave unassigned until presence, author stance, truth assessment and applicability are adjudicated. A supported negative assertion can be supported without misinformation.'),'annotator':('string','Person or system assigning the label.'),'annotation_method':('string','manual or named system/version.'),'notes':('string?','Context, ambiguity and decision rationale.')}
CONTEXT={
'datacommons':'rating_value, best_rating, worst_rating: unconverted source scale; appearance: source appearance description; publisher_url: declared organization URL; source_type: ClaimReview.',
'idir':'taxonomy: original classification code; retrieval_date_raw: source dataset collection date, not claim/review date; fact_checker: named reviewer.',
'pubhealth':'fact_checkers: original reviewer text; subjects: original topic text; evidence_sources_raw: verbatim citation field, not necessarily URLs.',
'averitec':'reporting_source: original platform/publication; location_ISO_code: source country code; claim_types, fact_checking_strategies: source lists; cached_original_claim_url: archived original appearance; required_reannotation: original quality-control flag.',
'fakecovid':'collection_url: Poynter/reference entry; reference_category_title: original category-prefixed title; original_article_language: language of article, not necessarily claim text; countries: unstandardized source country fields; category: original content category.',
'electionrumors2022':'states: source state text; related_coverage_raw: original related coverage links/text, without assigning a verdict; collection_period: dataset-wide collection interval.',
'claimskg':'query_file: saved SPARQL selection; rating_provenance: endpoint property used; upstream_language_tag: unverified literal language tag; pre_quarantine_assessment: result of the former literal-label mapping; rating_audit_status: reason for quarantine. Live endpoint can differ from the 2023 downloadable release.',
'avaaz':'linked_fact_checks: linked review URLs from narrative row; report_period: aggregate study interval, not an individual claim date.',
'linked_reviews':'For structured records: same ClaimReview keys as datacommons. For headline-only records: discovered_from names the bounded archive/report used to find the page.',
'covidfact (local only)':'flair: original Reddit-category field; gold_source is mapped to original_claim_url, not evidence URL.',
'monant_restricted (local only)':'queries, category, created_at, updated_at preserve original metadata. Database timestamps are not claim/review publication dates.'}
SOURCES={
'idir':dict(title='IDIR COVID-19 Facts',url='https://github.com/idirlab/covid19data',citation='IDIR Research Laboratory, University of Texas at Arlington; COVID19 Facts dataset repository.',coverage='COVID-19 claim-debunking and fact-only workbooks; all downloaded FAQ workbooks remain local supporting resources.',caveat='GPL repository declaration. Fact-only statements have no inferred true label. Original workbooks included as source material.'),
'pubhealth':dict(title='PUBHEALTH',url='https://github.com/neemakot/Health-Fact-Checking',citation='Kotonya and Toni (2020), Explainable Automated Fact-Checking for Public Health Claims, EMNLP. https://aclanthology.org/2020.emnlp-main.623/',coverage='Actual supplied train/dev/test TSVs; topic-filtered subset distributed.',caveat='MIT repository declaration. Raw ZIP contains article bodies and stays local. Schema/label noise retained as flags; published row counts differ from actual parsed usable records.'),
'averitec':dict(title='AVeriTeC',url='https://github.com/MichSchli/AVeriTeC',citation='Schlichtkrull, Guo and Vlachos (2023), AVeriTeC: A Dataset for Real-world Claim Verification with Evidence from the Web. https://arxiv.org/abs/2305.13117',coverage='Public train/dev JSON only, topic-filtered; question/answer evidence retained.',caveat='CC-BY-NC-4.0 declaration on author-hosted release card https://huggingface.co/chenxwh/AVeriTeC. No knowledge store, model or test assets downloaded.'),
'fakecovid':dict(title='FakeCovid July2020',url='https://github.com/Gautamshahi/FakeCovid',citation='Shahi and Nandini (2020), FakeCovid: A Multilingual Cross-domain Fact Check News Dataset for COVID-19. https://arxiv.org/abs/2006.11343',coverage='July CSV only; earlier overlapping release omitted.',caveat='CC0 repository declaration. title retained as source claim text, source_title separately as review title. Claim-title language not inferred from article language. Full content_text omitted.'),
'electionrumors2022':dict(title='ElectionRumors2022',url='https://zenodo.org/records/12019800',citation='Schafer, Duskin et al., ElectionRumors2022. DOI: 10.5281/zenodo.12019800.',coverage='All 135 rumor-table rows. No tweet/source/domain tables or tweet hydration.',caveat='CC-BY-SA-4.0 in Zenodo metadata. Narrative title is not an individual checked proposition, related_coverage does not itself assign truth or stance.'),
'datacommons':dict(title='Data Commons / Google Fact Check Markup Tool feed',url='https://www.datacommons.org/factcheck/download',citation='Data Commons Fact Check Data; Google Fact Check Markup Tool ClaimReview feed, retrieved in collection snapshot.',coverage='ClaimReview entries with nonempty claimReviewed, selected by English topic patterns; MediaReview excluded.',caveat='CC-BY collection declaration; publisher rights remain distinct. No per-item sdLicense was supplied in this snapshot. No full article bodies, images, logos or social posts redistributed.'),
'claimskg':dict(title='ClaimsKG live SPARQL topic query',url='https://data.gesis.org/claimskg/site/',citation='Tchechmedjiev et al. (2019), ClaimsKG: A Live Knowledge Graph of Fact-Checked Claims; subsequent ClaimsKG releases and contributors listed on source site.',coverage='Bounded live query of claim text/review URL/rating/review date; saved query and response checksum. NOT a complete dump or fixed January 2023 snapshot.',caveat='CC-BY-NC-SA-4.0 plus research-only site condition. Endpoint contains later records than the downloadable release description. Query returns claim/review pairs and may include repeated rows. In release 1.1, all endpoint truth labels and language tags are quarantined: three Full Fact examples contradicted imported TRUE values; original endpoint values are retained, not silently reversed.'),
'avaaz':dict(title='Avaaz anti-racism protest disinformation snapshot',url='https://secure.avaaz.org/campaign/en/anti_protest_disinformation/',citation='Avaaz (2020), Anti-Racism Protests: Divisive disinformation narratives go viral on Facebook.',coverage='12 narrative names and linked fact-check references from first report table.',caveat='Reference metadata only; no report prose, screenshots, reach estimates or full publisher articles. No per-row false verdict inferred from the report framing.'),
'linked_reviews':dict(title='Bounded January 6 and BLM review references',url='https://www.politifact.com/article/2022/jan/04/jan-6-capitol-attack-year-debunking-false-narrativ/',citation='Individual publishers identified by record URL; discovered via PolitiFact Jan. 6 roundup, FactCheck.org BLM archive, and Avaaz narrative references.',coverage='30 unique linked pages attempted; structured ClaimReview where present, otherwise headline-only reference.',caveat='Reference metadata only; article bodies stay local. Reuters denied access; failures retained. Discovery limited to main article/table/archive headings, not unrelated navigation/recent-story lists.'),
'covidfact':dict(title='COVID-Fact',url='https://github.com/asaakyan/covidfact',citation='Saakyan, Chakrabarty and Muresan (2021), COVID-Fact. https://aclanthology.org/2021.acl-long.165/',coverage='Main JSONL acquired locally; no training code/model assets.',caveat='No explicit dataset license located. Entire dataset and derivatives excluded from archive. REFUTED records marked generated_counterclaim based on described construction; inspect before use.'),
'monant_restricted':dict(title='Monant public sample',url='https://github.com/kinit-sk/medical-misinformation-dataset',citation='Srba et al. (2022), Monant Medical Misinformation Dataset: Mapping Articles to Fact-Checked Claims. https://arxiv.org/abs/2204.12294',coverage='Public sample CSVs acquired locally. Full Zenodo release restricted and not downloaded.',caveat='Source explicitly forbids redistribution outside the access request. ALL sample data and normalized derivatives excluded from shareable archive, despite public download availability.'),
'factcheck_insights':dict(title='Fact-Check Insights',url='https://www.factcheckinsights.org/download',citation='Duke Reporters’ Lab, Fact-Check Insights.',coverage='Access documentation only.',caveat='Registration/approval required. No credentials supplied, application submitted, or dataset acquired.'),
'electionmisinfo2020':dict(title='ElectionMisinfo2020',url='https://csss.uw.edu/node/7674',citation='Kennedy et al. (2022), Repeat Spreaders and Election Delegitimization.',coverage='Not acquired.',caveat='No verified public data download located in this collection pass. Not counted toward corpus coverage.')}

def main():
 # Deduplicate repeated collection attempts and include query acquisition.
 m=json.loads((ROOT/'collection_manifest.json').read_text());p=RAW/'claimskg/query_manifest.json'
 if p.exists():m.append(json.loads(p.read_text()))
 m=list({(x['source'],x.get('file'),x.get('url')):x for x in m}.values());m.sort(key=lambda x:(x['source'],x.get('file','')))
 (ROOT/'collection_manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 prov=OUT/'provenance';prov.mkdir(exist_ok=True);shutil.copy2(ROOT/'collection_manifest.json',prov/'upstream_manifest.json');shutil.copy2(ROOT/'reference_links.json',prov/'reference_links.json');shutil.copy2(RAW/'claimskg/query.rq',prov/'claimskg_query.rq')
 for p in RAW.glob('*/revision.json'):shutil.copy2(p,prov/(p.parent.name+'_revision.json'))
 dictionary={'schema_version':'1.1.0','formats':{'jsonl':'UTF-8; null is missing; arrays/objects retain native types.','csv':'UTF-8, RFC4180 quoting; missing scalar values empty, booleans true/false; nested fields JSON-encoded. Read identifiers as strings. CSV is a convenience view; JSONL is canonical.'},'records':{k:{'type':t,'description':v} for k,(t,v) in FIELDS.items()},'claims':{k:{'type':t,'description':v} for k,(t,v) in CLAIMS.items()},'evidence':{k:{'type':t,'description':v} for k,(t,v) in EV.items()},'annotation_template':{k:{'type':t,'description':v} for k,(t,v) in ANNOT.items()},'context_by_dataset':CONTEXT}
 (OUT/'data_dictionary.json').write_text(json.dumps(dictionary,indent=2,ensure_ascii=False)+'\n')
 with (OUT/'data_dictionary.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['table','field','type','description'])
  for table,fields in [('records',FIELDS),('claims',CLAIMS),('evidence',EV),('annotation_template',ANNOT)]:
   for k,(t,v) in fields.items():w.writerow([table,k,t,v])
 md=['# Data dictionary','', 'Schema version: **1.1.0**. JSONL is canonical. Missing scalar values are JSON `null` or empty CSV cells. CSV arrays/objects contain JSON. Boolean CSV cells are `true`/`false`. All identifiers are text. No post stance, claim presence or independent truth assessment has been inferred.','']
 for table,fields in [('records',FIELDS),('claims',CLAIMS),('evidence',EV),('annotation_template',ANNOT)]:
  md+=['## '+table,'','| Field | Type | Meaning |','|---|---|---|']
  for k,(t,v) in fields.items():md.append('| `'+k+'` | '+t.replace('|','\\|')+' | '+v.replace('|','\\|')+' |')
  md.append('')
 md+=['## Source-specific context','']
 for ds,v in CONTEXT.items():md+=['### '+ds,'',v,'']
 md+=['## Supporting file schemas','',
 '`sources.csv`: dataset (join key), title, url, citation, license, distribution_tier, records (distributed topic-filtered rows), coverage, caveat.','',
 '`provenance/upstream_manifest.json`: source, file, url, role (data/documentation/reference), retrieved_at (UTC), status (downloaded/failed), bytes and sha256 for successful artifacts, error for failed attempts. A path in the manifest does not mean the raw file is redistributed.','',
 '`statistics.json`: created_at; total_normalized (including local-only and off-topic rows); distributed_records; unique_exact_claims; seed_candidate_records; historical_view_records; focused_views (narrow literal-term view counts); evidence_rows; local_only_records; normalized_by_dataset (all parsed usable inputs) and by_dataset/by_topic/by_assessment/by_text_kind (distributed selection) counts; missing and per_dataset_missing null counts; rejections grouped by cause. Topic totals overlap.','',
 '`source_schema_inventory.json`: files lists source dataset, file, format, columns, optional workbook sheet, physical parsed row count and input object type counts. deliberate_omissions lists excluded fields and assets by source; raw inputs remain local.','', '`normalization_rules.json`: version, topic_regex, rating_map and source_terms. These are the executable selection/mapping rules, not trained models.','',
 '`validation.json`: checks and pass/fail evidence from validate.py. `CHECKSUMS.sha256`: SHA-256 and relative path for each packaged file except itself. Archive .sha256 is outside the archive.','',
 '## SQLite representation','', 'Tables claims, records and evidence have the same documented columns. Booleans are INTEGER 0/1, missing values are SQL NULL, and arrays/objects are JSON TEXT. Foreign keys enforce records.claim_id → claims.claim_id and evidence.record_id → records.record_id. Indexes cover claim IDs, source IDs, review groups and evidence owners. Views covid_vaccine_health, election_jan6, blm_civil_rights overlap; civicwatch_2020_2021 uses claim date then review date. claim_search is an FTS5 virtual table with claim_id and claim_text.','', '## Date semantics','',
 'The 2020–2021 view uses claim_date when present, otherwise review_date. It excludes undated records and does not infer dates from a narrative mentioning a year. Dataset retrieval dates and study intervals are preserved separately. A later review of a historical event may therefore be absent from this view.','',
 '## Normalization and limits','',
 'Exact text grouping merges only compatibility Unicode, case, typographic quote and whitespace differences. It does not merge paraphrases, resolve attribution, strip negation or decide which source is correct. Review rows remain separate and contradictory ratings are visible. Topic selection uses English regular expressions on claim text/review title plus documented dataset/context tags. Non-English and implicit references can be missed; broad health and election terms can include out-of-scope material. All records require manual review.']
 (OUT/'DATA_DICTIONARY.md').write_text('\n'.join(md)+'\n')
 with (OUT/'sources.csv').open('w',newline='') as f:
  fields=['dataset','title','url','citation','license','distribution_tier','records','coverage','caveat'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  for ds,x in SOURCES.items():w.writerow(dict(dataset=ds,**x,license=SOURCE_RULES.get(ds,('Not acquired','not_acquired'))[0],distribution_tier=SOURCE_RULES.get(ds,('','not_acquired'))[1],records=S['by_dataset'].get(ds,0)))
 lines=['# Sources, attribution and distribution terms','','This is a collection of separately sourced records, **not one uniformly licensed dataset**. Retain this document, sources.csv and provenance when sharing. The combined release is intended for noncommercial academic/research collaboration. Source-specific conditions (including attribution, ShareAlike, GPL and research-only restrictions) continue to apply. Publisher article rights are separate from metadata compilation terms. No broad license for the combined corpus is asserted.','']
 for ds,x in SOURCES.items():
  lic,tier=SOURCE_RULES.get(ds,('Not acquired','not_acquired'))
  lines += ['## '+x['title'], '',f'- Dataset ID: `{ds}`',f'- Source: {x["url"]}',f'- Attribution: {x["citation"]}',f'- Terms: {lic}; distribution tier `{tier}`.',f'- Distributed records: {S["by_dataset"].get(ds,0):,}',f'- Acquired scope: {x["coverage"]}',f'- Limitations: {x["caveat"]}','']
 (OUT/'SOURCES.md').write_text('\n'.join(lines)+'\n')
 licenses=OUT/'licenses';licenses.mkdir(exist_ok=True)
 for ds,name in [('idir','LICENSE'),('pubhealth','LICENSE'),('fakecovid','LICENSE'),('averitec','LICENSE_CARD.md')]:shutil.copy2(RAW/ds/name,licenses/(ds+'_'+name))
 # Source material needed to inspect/rebuild the GPL-declared IDIR transformations is small.
 for p in (RAW/'idir/fact_dataset').rglob('*.xlsx'):
  if 'question_' in str(p):continue
  target=OUT/'source_material/idir'/p.relative_to(RAW/'idir');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
 shutil.copy2(RAW/'idir/README.md',OUT/'source_material/idir/README.md')
 (licenses/'README.md').write_text('Source licenses are not replaced by a collective license. Additional declarations are recorded in SOURCES.md, the election Zenodo metadata and ClaimsKG source site. CC-BY: https://creativecommons.org/licenses/by/4.0/ ; CC-BY-SA: https://creativecommons.org/licenses/by-sa/4.0/ ; CC-BY-NC: https://creativecommons.org/licenses/by-nc/4.0/ ; CC-BY-NC-SA: https://creativecommons.org/licenses/by-nc-sa/4.0/ . Monant and COVID-Fact are excluded.\n')
 (prov/'electionrumors2022_record.json').write_text((RAW/'electionrumors2022/record.json').read_text())
 with (OUT/'annotation_template.csv').open('w',newline='') as f:csv.writer(f).writerow(ANNOT)
 schema={'$schema':'https://json-schema.org/draft/2020-12/schema','title':'CivicWatch source claim record','type':'object','required':list(FIELDS),'additionalProperties':False,'properties':{}}
 for k,(typ,_) in FIELDS.items():
  nullable=typ.endswith('?');typ=typ.rstrip('?');jtype={'array[string]':'array','object':'object','boolean':'boolean','integer':'integer'}.get(typ,'string');prop={'type':[jtype,'null'] if nullable else jtype}
  if jtype=='array':prop['items']={'type':'string'}
  schema['properties'][k]=prop
 schema['properties']['assessment']['enum']=['supported','mostly_supported','refuted','mostly_refuted','mixed','misleading','unsubstantiated','insufficient_evidence','satire','not_normalized']
 schema['properties']['distribution_tier']['enum']=['shareable','noncommercial','reference_only']
 (OUT/'record.schema.json').write_text(json.dumps(schema,indent=2)+'\n')
 counts='\n'.join(f'| {ds} | {n:,} |' for ds,n in S['by_dataset'].items())
 readme=f'''# CivicWatch claim corpus

Collection version **1.1.0** (supersedes the initial 1.0 collection). Snapshot timestamp: `{S['created_at']}` (UTC).

A research corpus for seed-claim discovery, claim matching, fact-check relevance and future stance annotation. This package contains documented source records, not a claim that the sources are infallible or that any CivicWatch legislator endorsed them.

## Start here

1. Open `seed_candidates.csv` to inspect screened assertion records. Every row still needs review.
2. Use `claims.csv` for an exact-text-grouped catalog and `records.jsonl` for all source assessments/provenance.
3. Join `records.evidence_ids` to `evidence.evidence_id` for citations, source summaries and AVeriTeC question/answer evidence.
4. Use the topic JSONL files or the historical view for smaller working sets.
5. Annotate real post–claim pairs using `annotation_template.csv`; truth, presence and stance are separate judgments.

## Contents

| File | Purpose |
|---|---|
| `records.jsonl`, `records.csv` | {S['distributed_records']:,} topic-selected source records; no source assessments discarded by deduplication |
| `claims.jsonl`, `claims.csv` | {S['unique_exact_claims']:,} exact-text groups, with all contributing record IDs and assessment categories |
| `seed_candidates.csv` | {S['seed_candidate_records']:,} mechanically screened record-level candidates, not finalized seeds |
| `evidence.jsonl`, `evidence.csv` | {S['evidence_rows']:,} evidence/reference rows |
| `topics/*.jsonl` | Overlapping health, election/Jan. 6 and BLM/civil-rights selections |
| `views/covid_vaccines.jsonl`, `views/january_6.jsonl`, `views/blm_protests.jsonl` | Narrow literal-term selections within the broader topic corpus; not semantic gold labels |
| `views/civicwatch_2020_2021.jsonl` | {S['historical_view_records']:,} records dated by claim date, else review date |
| `views/reference_only.jsonl` | Narrative/headline and bounded publisher-reference tier for inspection |
| `corpus.sqlite` | Indexed records/claims/evidence tables, topic/date views and full-text claim_search |
| `annotation_template.csv` | Empty annotation form; no invented legislative matches or stance labels |
| `DATA_DICTIONARY.md`, `data_dictionary.json`, `data_dictionary.csv` | Human and machine-readable field definitions, missingness and source context |
| `sources.csv`, `SOURCES.md`, `licenses/` | Attribution, access decisions and distinct redistribution terms |
| `provenance/` | Download URLs, hashes, revisions, bounded discovery URLs and SPARQL query |
| `normalization_rules.json`, `record.schema.json` | Topic/rating mappings and record schema |
| `source_schema_inventory.json` | Original file headers/counts and explicit omitted fields/assets |
| `statistics.json`, `validation.json` | Counts, missingness and integrity results |
| `scripts/` | Collection, normalization, documentation, validation and packaging code |
| `source_material/idir/` | Small original workbooks supporting GPL-declared source transformations |
| `CHECKSUMS.sha256` | Payload checksums |

JSONL is the authoritative format. UTF-8 CSV uses quoted fields; nested values are JSON strings, missing scalars are empty, booleans are lowercase. Import IDs and text columns as text in spreadsheets, rather than allowing numeric/date/formula inference. The package deliberately omits full article bodies, social profiles, hydrated tweets, model assets, images and overlapping older releases.

## Search without loading a large spreadsheet

```sql
-- Open corpus.sqlite in DB Browser for SQLite or sqlite3.
SELECT c.claim_id, c.claim_text
FROM claim_search s JOIN claims c ON c.claim_id=s.claim_id
WHERE claim_search MATCH '"vaccine" AND "microchip"';

SELECT dataset, assessment, COUNT(*) AS records
FROM blm_civil_rights GROUP BY dataset, assessment;

SELECT r.claim_text, r.rating_original, r.review_url, e.question, e.text, e.source_url
FROM records r JOIN evidence e ON e.record_id=r.record_id
WHERE r.dataset='averitec' LIMIT 20;
```

SQLite nested columns are JSON text; booleans are 0/1 and missing values SQL NULL. `claim_search` is an FTS5 index of exact-text-grouped claims; it does not perform semantic matching. The same source-specific licenses apply to the SQLite copy.

## Coverage

| Source | Distributed records |
|---|---:|
{counts}

Topic counts overlap: {S['by_topic']['covid_vaccine_health']:,} health; {S['by_topic']['election_jan6']:,} election/Jan. 6; {S['by_topic']['blm_civil_rights']:,} BLM/civil-rights records. These are globally sourced, potentially multilingual records across all available years, not a representative U.S. legislative sample. English keyword retrieval is incomplete for non-English and implicit references. Civil-rights includes protest-related narratives; topic membership is a retrieval aid, not an adjudication.

## What was and was not inferred

- Claim wording was not rewritten, negated or translated.
- Source ratings were mapped using a conservative, exact label lookup. Unknown ratings remain `not_normalized`. ClaimsKG ratings are now quarantined as `not_normalized` because verified publisher pages contradicted categorical endpoint labels; original values and prior mappings are retained in context. ClaimsKG language tags also require verification.
- Claim dates, review dates, retrieval dates and collection periods are distinct. Partial/invalid/future dates stay raw and are flagged.
- Identical normalized text is grouped; paraphrases are not automatically collapsed. Distinct source reviews remain separate, including inconsistent assessments.
- Generated examples in COVID-Fact and all Monant sample data remain local and are **not included**, due to unclear or restrictive redistribution terms.
- No stance or claim-presence labels were inferred for posts. Retweets, quotation, negation and corrective language require separate annotation.
- `seed_candidate` means mechanically eligible for inspection, not ready for automatic truth or propagation labeling. Questions, narrative summaries, fact-only statements and review headlines are not promoted to seed assertions by that flag.
- Retrieval proves only that the recorded artifact was accessible at collection time. Review links were not all checked for current availability.

## Access gaps and practical next steps

Fact-Check Insights requires approval and was not acquired. ElectionMisinfo2020 had no verified public data release located during this pass. The full Monant release is access-controlled. Two Reuters review pages denied access; their URLs and failures are documented, not bypassed. ClaimsKG was obtained via a live query, not the dated downloadable release. No claim is made that this package covers every claim about these events.

For a demonstration, manually accept a balanced set from each topic, preserve precise entity/time/location context, and add paraphrase/negation examples as annotations rather than changing canonical source assertions. Keep evaluation splits separate from development and check exact duplicates across sources before testing models.

## Sharing

This is intended as a **noncommercial academic/research collection of separately licensed sources**. Keep the source terms and provenance. Do not strip license/source fields or treat publisher article bodies as licensed by the metadata feed. See `SOURCES.md` for per-source conditions and ShareAlike/GPL obligations. The local `upstream/` and `local/` directories are intentionally outside this archive; do not distribute those directories indiscriminately.

## Rebuild and inspect

See `scripts/README.md`. The distributed package can be read and validated without network access; recollection requires network access and source availability. Pinning and checksums document this snapshot, but remote feeds may change. No existing CivicWatch database or app data was modified by this collection.
'''
 if (OUT/'refinement/REFINEMENT_REPORT.md').exists():
  readme=readme.replace('## Start here','## Refinement and correction in release 1.1\n\nRead `refinement/REFINEMENT_REPORT.md` for the full-table lexical pilot, quality examples, team review queues and limits on interpreting candidate counts. ClaimsKG assessments/language tags are quarantined, as is a verified IDIR claim/review mismatch. The original 1.0 seed screen is superseded. New stance forms distinguish support/refutation of the exact reference assertion from any later misinformation-role interpretation.\n\n## Start here',1)
 (OUT/'README.md').write_text(readme)
 print('Documentation written')
if __name__=='__main__':main()
