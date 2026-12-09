# CivicWatch claim corpus

The corpus was collected for claim seeding, relevance checking and future post–claim stance annotation. It does not label any legislator as propagating misinformation.

## Deliverables

- [Shareable ZIP](../datasets/claims-corpus/artifacts/civicwatch-claims-corpus-v1.1.zip)
- [ZIP checksum](../datasets/claims-corpus/artifacts/civicwatch-claims-corpus-v1.1.zip.sha256)
- [Release README](../datasets/claims-corpus/release/README.md)
- [Comprehensive data dictionary](../datasets/claims-corpus/release/DATA_DICTIONARY.md)
- [Source and licensing notes](../datasets/claims-corpus/release/SOURCES.md)
- [Validation report](../datasets/claims-corpus/release/validation.json)
- [Rebuild instructions](../scripts/claims-corpus/README.md)

## Snapshot

- 35,531 source records across nine distributed source collections.
- 24,807 exact-text claim groups; source assessments remain separate.
- 21,527 record-level seed candidates requiring manual review.
- 29,116 evidence/reference entries.
- 15,733 records in the date-based 2020–2021 view.
- Topic views overlap: 30,954 health, 4,266 election/Jan. 6 and 530 BLM/civil-rights records.

The release includes CSV, canonical JSONL and indexed SQLite formats, narrower event views, an empty colleague annotation template, original-field inventory, pinned source revisions, download hashes and source-specific terms. Missing values remain explicit. Topic selection is rule-based and can contain false positives or miss implicit/non-English references.

## Distribution boundary

The combined archive is for noncommercial academic/research collaboration under the distinct source terms documented inside. It has no blanket license. Monant sample data and COVID-Fact are kept local and excluded from the ZIP because of explicit sharing restrictions or an unresolved dataset license. Full publisher article bodies, social-post corpora and model assets are also omitted.

Fact-Check Insights requires approval and was not acquired. No verified public ElectionMisinfo2020 download was located. The full Monant release remains restricted. Two Reuters pages denied access; failures are documented without bypassing access controls.

The local dataset workspace is Git-ignored; the pipeline and this overview remain in the repository. Original data, restricted local derivatives and shareable outputs occupy separate directories. Existing CivicWatch app changes and its PostgreSQL database were left untouched by this collection.

## Refinement update

Release 1.1 supersedes the original seed screen. ClaimsKG assessment/language fields and a verified IDIR claim/review mismatch are quarantined. See [the refinement overview](CLAIMS_REFINEMENT.md) for actual CivicWatch discovery counts, quality examples and team review queues.
