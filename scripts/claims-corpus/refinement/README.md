# Refinement pipeline

This pipeline audits the source corpus and performs a read-only lexical pilot against the local CivicWatch PostgreSQL database. It does not label all tweets, modify database tables or estimate misinformation prevalence.

From the CivicWatch repository root, after building the core corpus:

```bash
python3 -m pip install -r scripts/claims-corpus/refinement/requirements.txt
python3 scripts/claims-corpus/refinement/language_audit.py
python3 scripts/claims-corpus/refinement/scan_posts.py
python3 scripts/claims-corpus/refinement/analyze_posts.py
python3 scripts/claims-corpus/refinement/residual_sample.py
python3 scripts/claims-corpus/refinement/audit_claims.py
python3 scripts/claims-corpus/refinement/provisional_examples.py
python3 scripts/claims-corpus/refinement/build_handoff.py
python3 scripts/claims-corpus/refinement/test_refinement.py
```

The core pipeline also needs its documented requirements (notably openpyxl and python-dateutil). Use a temporary virtual environment rather than changing system Python. language_audit.py can use an existing installation; its /tmp path is an optional local dependency fallback.

scan_posts.py reads DATABASE_URL from the local .env or process environment without printing credentials. PostgreSQL is forced read-only, the query has a timeout, and a file lock prevents concurrent scans. The prefilter is broader than the family rules. Full-table coverage does not establish semantic recall. All pilot definitions are in families.json; sharper signals and normalization are in text.py. Raw text variants are retained locally and source-row IDs remain traceable.

verified_issues.json is consumed by core normalization to quarantine a confirmed claim/review mismatch; ClaimsKG truth/language quarantine is applied at source level. The ledger records why. Do not silently change source verdicts or train on provisional teaching labels as if they were human gold labels.

Outputs are split into refinement/local (stored tweet text, raw exports, local indices and exploratory annotations) and refinement/handoff (ID-only samples, reference claims, metrics, dictionaries and templates). Copy only the handoff into a distributable release. No full tweet text is included in the shared handoff.
