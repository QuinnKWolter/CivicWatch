# Claim corpus tooling

These scripts operate on downloaded research datasets. They do not write to the CivicWatch database or app fixture.

From this repository root:

```bash
python3 -m venv /tmp/civicwatch-corpus-venv
/tmp/civicwatch-corpus-venv/bin/pip install -r scripts/claims-corpus/requirements.txt
/tmp/civicwatch-corpus-venv/bin/python scripts/claims-corpus/collect.py
/tmp/civicwatch-corpus-venv/bin/python scripts/claims-corpus/collect_claimskg.py
/tmp/civicwatch-corpus-venv/bin/python scripts/claims-corpus/collect_references.py
/tmp/civicwatch-corpus-venv/bin/python scripts/claims-corpus/normalize.py
/tmp/civicwatch-corpus-venv/bin/python scripts/claims-corpus/document.py
/tmp/civicwatch-corpus-venv/bin/python scripts/claims-corpus/inventory.py
/tmp/civicwatch-corpus-venv/bin/python scripts/claims-corpus/sqlite_export.py
/tmp/civicwatch-corpus-venv/bin/python scripts/claims-corpus/test_normalize.py
python3 scripts/claims-corpus/validate.py --release datasets/claims-corpus/release --write-report
python3 scripts/claims-corpus/package.py
```

Use `CIVICWATCH_CORPUS_ROOT=/absolute/path` to change the corpus directory. Collection keeps `upstream/` separate from `release/` and `local/`. Only `release/` is packaged. The ZIP contains the same scripts under `scripts/claims-corpus/`; from an extracted ZIP, set the corpus root to a new workspace directory before recollecting. Do not point a recollection job at the extracted release itself.

To inspect or validate an already extracted archive, no downloads or optional packages are required:

```bash
python3 scripts/claims-corpus/validate.py --release .
sqlite3 corpus.sqlite 'SELECT dataset, COUNT(*) FROM records GROUP BY dataset;'
```

`collect.py` downloads selected files and publisher documentation. GitHub files use commit-pinned URLs. Already cached files are reused; recorded hashes identify actual local content. Delete only the relevant cache if intentionally refreshing. Dynamic feeds and SPARQL results can change, so a fresh collection is a new snapshot, not a promise to reproduce remote historical content. Normalization reruns against the retained snapshot are deterministic.

`normalize.py` preserves source verdicts and exact-text groups. It does not use LLMs or silently reconcile disagreements. It stores all normalized inputs locally, but only topical rows with permitted distribution tiers enter the release. Monant sample data and COVID-Fact remain local. Full publisher HTML, article bodies and model assets are not packaged. The metadata snapshot is the reproducibility record; downloaded source artifacts remain in upstream/.

`validate.py` checks documented columns/types, primary/foreign keys, counts, CSV/JSON nested round trips, candidate screens, dates, views, source attribution coverage, excluded sources, SQLite integrity and checksum manifests when present. `package.py` builds a ZIP with a fixed file allowlist rooted in release/, adds file checksums, tests ZIP CRCs and writes an archive SHA-256. Source scripts and documentation are included so colleagues can inspect the process.

No credentials, API keys, restricted full-dataset downloads, tweet hydration, database preparation or source website access-control bypasses are used. HTTP failures remain in the manifest.
