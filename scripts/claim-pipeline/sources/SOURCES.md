# Sources, attribution and distribution terms

This is a collection of separately sourced records, **not one uniformly licensed dataset**. Retain this document, sources.csv and provenance when sharing. The combined release is intended for noncommercial academic/research collaboration. Source-specific conditions (including attribution, ShareAlike, GPL and research-only restrictions) continue to apply. Publisher article rights are separate from metadata compilation terms. No broad license for the combined corpus is asserted.

## IDIR COVID-19 Facts

- Dataset ID: `idir`
- Source: https://github.com/idirlab/covid19data
- Attribution: IDIR Research Laboratory, University of Texas at Arlington; COVID19 Facts dataset repository.
- Terms: GPL-3.0 (repository declaration); distribution tier `shareable`.
- Distributed records: 7,983
- Acquired scope: COVID-19 claim-debunking and fact-only workbooks; all downloaded FAQ workbooks remain local supporting resources.
- Limitations: GPL repository declaration. Fact-only statements have no inferred true label. Original workbooks included as source material.

## PUBHEALTH

- Dataset ID: `pubhealth`
- Source: https://github.com/neemakot/Health-Fact-Checking
- Attribution: Kotonya and Toni (2020), Explainable Automated Fact-Checking for Public Health Claims, EMNLP. https://aclanthology.org/2020.emnlp-main.623/
- Terms: MIT (repository declaration); distribution tier `shareable`.
- Distributed records: 4,037
- Acquired scope: Actual supplied train/dev/test TSVs; topic-filtered subset distributed.
- Limitations: MIT repository declaration. Raw ZIP contains article bodies and stays local. Schema/label noise retained as flags; published row counts differ from actual parsed usable records.

## AVeriTeC

- Dataset ID: `averitec`
- Source: https://github.com/MichSchli/AVeriTeC
- Attribution: Schlichtkrull, Guo and Vlachos (2023), AVeriTeC: A Dataset for Real-world Claim Verification with Evidence from the Web. https://arxiv.org/abs/2305.13117
- Terms: CC-BY-NC-4.0 (author-hosted release card); distribution tier `noncommercial`.
- Distributed records: 964
- Acquired scope: Public train/dev JSON only, topic-filtered; question/answer evidence retained.
- Limitations: CC-BY-NC-4.0 declaration on author-hosted release card https://huggingface.co/chenxwh/AVeriTeC. No knowledge store, model or test assets downloaded.

## FakeCovid July2020

- Dataset ID: `fakecovid`
- Source: https://github.com/Gautamshahi/FakeCovid
- Attribution: Shahi and Nandini (2020), FakeCovid: A Multilingual Cross-domain Fact Check News Dataset for COVID-19. https://arxiv.org/abs/2006.11343
- Terms: CC0-1.0 (repository declaration); distribution tier `shareable`.
- Distributed records: 7,623
- Acquired scope: July CSV only; earlier overlapping release omitted.
- Limitations: CC0 repository declaration. title retained as source claim text, source_title separately as review title. Claim-title language not inferred from article language. Full content_text omitted.

## ElectionRumors2022

- Dataset ID: `electionrumors2022`
- Source: https://zenodo.org/records/12019800
- Attribution: Schafer, Duskin et al., ElectionRumors2022. DOI: 10.5281/zenodo.12019800.
- Terms: CC-BY-SA-4.0 (Zenodo record); distribution tier `shareable`.
- Distributed records: 135
- Acquired scope: All 135 rumor-table rows. No tweet/source/domain tables or tweet hydration.
- Limitations: CC-BY-SA-4.0 in Zenodo metadata. Narrative title is not an individual checked proposition, related_coverage does not itself assign truth or stance.

## Data Commons / Google Fact Check Markup Tool feed

- Dataset ID: `datacommons`
- Source: https://www.datacommons.org/factcheck/download
- Attribution: Data Commons Fact Check Data; Google Fact Check Markup Tool ClaimReview feed, retrieved in collection snapshot.
- Terms: CC-BY (collection; see publisher terms); distribution tier `shareable`.
- Distributed records: 10,479
- Acquired scope: ClaimReview entries with nonempty claimReviewed, selected by English topic patterns; MediaReview excluded.
- Limitations: CC-BY collection declaration; publisher rights remain distinct. No per-item sdLicense was supplied in this snapshot. No full article bodies, images, logos or social posts redistributed.

## ClaimsKG live SPARQL topic query

- Dataset ID: `claimskg`
- Source: https://data.gesis.org/claimskg/site/
- Attribution: Tchechmedjiev et al. (2019), ClaimsKG: A Live Knowledge Graph of Fact-Checked Claims; subsequent ClaimsKG releases and contributors listed on source site.
- Terms: CC-BY-NC-SA-4.0; research purposes only; distribution tier `noncommercial`.
- Distributed records: 4,270
- Acquired scope: Bounded live query of claim text/review URL/rating/review date; saved query and response checksum. NOT a complete dump or fixed January 2023 snapshot.
- Limitations: CC-BY-NC-SA-4.0 plus research-only site condition. Endpoint contains later records than the downloadable release description. Query returns claim/review pairs and may include repeated rows. In release 1.1, all endpoint truth labels and language tags are quarantined: three Full Fact examples contradicted imported TRUE values; original endpoint values are retained, not silently reversed.

## Avaaz anti-racism protest disinformation snapshot

- Dataset ID: `avaaz`
- Source: https://secure.avaaz.org/campaign/en/anti_protest_disinformation/
- Attribution: Avaaz (2020), Anti-Racism Protests: Divisive disinformation narratives go viral on Facebook.
- Terms: Publisher copyright; reference index only; distribution tier `reference_only`.
- Distributed records: 12
- Acquired scope: 12 narrative names and linked fact-check references from first report table.
- Limitations: Reference metadata only; no report prose, screenshots, reach estimates or full publisher articles. No per-row false verdict inferred from the report framing.

## Bounded January 6 and BLM review references

- Dataset ID: `linked_reviews`
- Source: https://www.politifact.com/article/2022/jan/04/jan-6-capitol-attack-year-debunking-false-narrativ/
- Attribution: Individual publishers identified by record URL; discovered via PolitiFact Jan. 6 roundup, FactCheck.org BLM archive, and Avaaz narrative references.
- Terms: Publisher copyright; reference index only; distribution tier `reference_only`.
- Distributed records: 28
- Acquired scope: 30 unique linked pages attempted; structured ClaimReview where present, otherwise headline-only reference.
- Limitations: Reference metadata only; article bodies stay local. Reuters denied access; failures retained. Discovery limited to main article/table/archive headings, not unrelated navigation/recent-story lists.

## COVID-Fact

- Dataset ID: `covidfact`
- Source: https://github.com/asaakyan/covidfact
- Attribution: Saakyan, Chakrabarty and Muresan (2021), COVID-Fact. https://aclanthology.org/2021.acl-long.165/
- Terms: Unspecified dataset license; distribution tier `local_only`.
- Distributed records: 0
- Acquired scope: Main JSONL acquired locally; no training code/model assets.
- Limitations: No explicit dataset license located. Entire dataset and derivatives excluded from archive. REFUTED records marked generated_counterclaim based on described construction; inspect before use.

## Monant public sample

- Dataset ID: `monant_restricted`
- Source: https://github.com/kinit-sk/medical-misinformation-dataset
- Attribution: Srba et al. (2022), Monant Medical Misinformation Dataset: Mapping Articles to Fact-Checked Claims. https://arxiv.org/abs/2204.12294
- Terms: Research only; no redistribution outside access request; distribution tier `local_only`.
- Distributed records: 0
- Acquired scope: Public sample CSVs acquired locally. Full Zenodo release restricted and not downloaded.
- Limitations: Source explicitly forbids redistribution outside the access request. ALL sample data and normalized derivatives excluded from shareable archive, despite public download availability.

## Fact-Check Insights

- Dataset ID: `factcheck_insights`
- Source: https://www.factcheckinsights.org/download
- Attribution: Duke Reporters’ Lab, Fact-Check Insights.
- Terms: Not acquired; distribution tier `not_acquired`.
- Distributed records: 0
- Acquired scope: Access documentation only.
- Limitations: Registration/approval required. No credentials supplied, application submitted, or dataset acquired.

## ElectionMisinfo2020

- Dataset ID: `electionmisinfo2020`
- Source: https://csss.uw.edu/node/7674
- Attribution: Kennedy et al. (2022), Repeat Spreaders and Election Delegitimization.
- Terms: Not acquired; distribution tier `not_acquired`.
- Distributed records: 0
- Acquired scope: Not acquired.
- Limitations: No verified public data download located in this collection pass. Not counted toward corpus coverage.
