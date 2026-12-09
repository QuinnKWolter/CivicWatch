# CivicWatch claim pipeline in the local demo

From the repository root, run `python3 scripts/claim-pipeline/prepare.py`. The command builds the pilot registry and a local review index from the existing refinement scan and prototype handoffs. Start the usual local CivicWatch demo and open `/claims/review` from **Trace a claim**. The review route is available through loopback in development. To use a local production build, set `CIVICWATCH_LOCAL_CLAIM_REVIEW=1` and bind the web process to loopback. Keep this route off shared deployments. Use `CIVICWATCH_CLAIM_REVIEW_DIRECTORY` or `CIVICWATCH_CLAIM_REGISTRY` when running outside the workspace.

The index has 13,629 distinct candidate posts. Topics can overlap.

| Topic | Lexical candidates | Prior presence-prototype matches |
|---|---:|---:|
| COVID-19 and vaccines | 4,334 | 91 |
| Elections and January 6 | 5,145 | 64 |
| Black Lives Matter and civil rights | 4,159 | 13 |

Filter by topic, claim family or review status. Select posts across pages and download the selection as a JSON list of post keys. To add a local Ollama pass, run:

```sh
data_dir=datasets/claims-corpus/refinement/local/pipeline
python3 scripts/claim-pipeline/pipeline.py run scan "$data_dir/candidates.jsonl" "$data_dir/results.jsonl" \
  --priority-only --cache "$data_dir/cache.sqlite"
```

Refresh the page and choose **Ollama matches** or **Ollama uncertain**. Each result identifies the exact source record, shows the model's evidence and reason, and separates source rating from author stance. Omit `--priority-only` for the full lexical candidate queue. Results live under the ignored local data directory. The review route reads its input and results from versioned local files.

To show extracted assertions and fact-check relevance in the same view, use the downloaded selection to create a local text-bearing input, then run the checker.

```sh
python3 scripts/claim-pipeline/pipeline.py subset "$data_dir/candidates.jsonl" \
  /path/to/civicwatch-post-selection.json "$data_dir/selected.jsonl" --include-text
python3 scripts/claim-pipeline/pipeline.py check "$data_dir/selected.jsonl" "$data_dir/checks.jsonl" \
  --cache "$data_dir/cache.sqlite"
```

Refresh the page to see applicable reviews, their polarity, and reasons for setting aside other candidates.

## Evaluate on the reviewed teaching set

Preparation joins the reviewed stance labels to the local tweet text and exact corpus assertions in `$data_dir/stance-teaching.jsonl`. Use it to compare Ollama models on the teaching cases.

```sh
python3 scripts/claim-pipeline/pipeline.py run post "$data_dir/stance-teaching.jsonl" "$data_dir/stance-eval.jsonl" \
  --cache "$data_dir/cache.sqlite"
python3 scripts/claim-pipeline/evaluate.py "$data_dir/stance-teaching.jsonl" "$data_dir/stance-eval.jsonl"
```

In the local Ollama test, `qwen3:32b` passed 10 synthetic presence and stance cases and five synthetic relevance cases. It agreed with 13 of 22 reviewed teaching stances. Errors included quoted claims, sarcasm, and statements that shared topic words while making a different assertion. The runner treats bare retweets as uncertain about the author's stance, which also accounted for some differences from the teaching labels. These results support a reviewer pilot. Automated stance publication requires further calibration and an independently adjudicated evaluation set.

## Add your reviewed selection to the handoff

The default archive already contains the prior-presence IDs, seed registry, runner, examples and evaluation tools. To create a package with the IDs you select in the demo:

```sh
python3 scripts/claim-pipeline/package.py datasets/claims-corpus/artifacts/civicwatch-selected.zip \
  --selection /path/to/civicwatch-post-selection.json
```

Append `--include-text` for a text-bearing archive to transfer to an authorized local research machine. The selection is explicit and the package includes only those selected posts and their variants. See the [standalone runner guide](../scripts/claim-pipeline/README.md) for model setup and input formats.

## Three-claim trial

The local review queue links to the three-claim review. The trial presents three hand-selected posts per claim with direct corrections, reposts, reporting and misleading keyword matches. Reviewer notes are stored with the selected IDs in the repo. The local corpus supplies the tweet text. Open the details to compare reviewer labels with Ollama or inspect the relevance tests. In the local trial, `qwen3:8b` agreed with eight of nine post reviews and accepted all three applicable fact-checks while rejecting all three same-topic distractors. The model missed a tweet denying that Dominion changed any votes.

```sh
data_dir=datasets/claims-corpus/refinement/local/pipeline
python3 scripts/claim-pipeline/prepare_trial.py
python3 scripts/claim-pipeline/pipeline.py run scan "$data_dir/showcase-input.jsonl" \
  "$data_dir/showcase-results.jsonl" --model qwen3:8b --batch 3 --cache "$data_dir/cache.sqlite"
python3 scripts/claim-pipeline/pipeline.py run review "$data_dir/showcase-relevance-input.jsonl" \
  "$data_dir/showcase-relevance.jsonl" --model qwen3:8b --batch 3 --cache "$data_dir/cache.sqlite"
```

## Populate the Claims network

The local `/claims` route uses `claim-network.json` when available. To rebuild that file from the prepared corpus, pass the CivicWatch PostgreSQL dump to the builder. The builder reads legislator metadata with `pg_restore` and writes the local graph snapshot.

```sh
python3 scripts/claim-pipeline/build_network.py /path/to/civicwatch_postgres_full.dump
```

The snapshot includes selected claim mentions and corrections. The graph includes reposts in the mentions lane, and each repost’s author stance appears as unclear in the post detail.
