# CivicWatch claim pipeline

This package runs claim extraction, fact-check relevance, tweet matching and author stance through a local Ollama API. It uses Python 3.10+ and the standard library. The starter registry contains exact source assertions for 21 claim families, with original ratings, review URLs, publishers and dates where available. Each seed is marked `pilot` pending team sign-off. Use the pipeline for researcher review.

## Run on the home machine

Unzip into a working directory. Verify the packaged files with `sha256sum -c CHECKSUMS.sha256` on Linux. Start Ollama if needed, then pull the model and run the teaching cases.

```sh
ollama pull qwen3:32b
python pipeline.py run post evaluation/posts.jsonl post-results.jsonl
python evaluate.py evaluation/posts.jsonl post-results.jsonl
python pipeline.py run relevance evaluation/relevance_synthetic.jsonl relevance-results.jsonl
python evaluate.py evaluation/relevance_synthetic.jsonl relevance-results.jsonl
ollama ps
```

Use `python3` or `py -3` if your system uses that command for Python 3.10+. Check the processor column in `ollama ps` while the model is loaded. The model, quantization, context size and concurrent requests affect GPU memory. The starting configuration is one worker, batches of six and an 8,192-token context. If GPU residency is poor, compare a smaller model such as `qwen3:8b` on the same evaluation set. Increase `--workers` only after measuring throughput and memory on your machine. There are no model weights in the archive.

## Review the three-topic tweet subset

The default archive includes the IDs of posts previously marked present by Allen's prototype. These are leads for review. Use `data/prototype-post-ids.jsonl` to locate their text in the authorized local corpus. Text-bearing input can also come from a local selection export. For the selected subset, run:

```sh
python pipeline.py run scan data/selected-posts-with-text.jsonl results.jsonl
```

A scan row requires `post_key`, `text`, and `families` containing registry family IDs. The repository exporter also provides the tweet ID, original text variants and source-row IDs where available. Scan compares candidate posts against scoped primary assertions. `--priority-only` restricts the full candidate index to post–family pairs flagged by the presence prototype. `--topic` accepts `covid_vaccine_health`, `election_jan6`, or `blm_civil_rights`. `--include-controls` also evaluates the selected reference contrasts. Every text variant is identified by its SHA-256 digest and evaluated independently.

The JSONL result contains presence, character offsets into the exact variant (Unicode code points, end exclusive), direction relative to the reference as written, author stance, a reason and a missing-context flag. Presence and stance can differ during quotation or rebuttal. A post supporting a publisher-rated true assertion can get `supports_reference`. Keep that label and the source verdict separate in downstream analysis.

## Check new posts

```sh
python pipeline.py check posts.jsonl checked.jsonl
```

Input is one JSON object per line, for example `{"id":"case-1","text":"Vaccines do not cause autism."}`. The checker extracts grounded assertions, judges author stance toward each extracted assertion, and checks candidate reviews from the pilot registry. The output lists applicable and other reviews separately. For inverse-polarity matches, the original rating still refers to the publisher's wording. Optionally add `--google` and supply `GOOGLE_FACT_CHECK_API_KEY` in the environment to retrieve Google Fact Check Tools candidates as well. This sends extracted assertion text to Google. All Ollama calls default to `127.0.0.1:11434`.

For custom retrieval, use `run review` with input `{"id":"c1","submitted":"...","reviews":[{"claim":"...","rating_original":"...","review_url":"https://..."}]}`. Reviews are judged with ratings hidden. `run extract`, `run post` and `run relevance` also expose the individual components. The synthetic JSONL fixtures show the post and relevance input formats. `--limit` on `run` limits pairs and on `check` limits posts.

Rerun the same command with the same `--cache` file after interruption. Completed decisions are reused by model digest, prompt version, context size and exact inputs. A finished run atomically replaces its output file. Keep cache and results in the authorized workspace because evidence and reasons can contain tweet text. Use separate output paths when running concurrent jobs.

## Review and evaluation

- Start with the two synthetic teaching sets. They cover polarity reversal, negation, quotes, neutral reporting, retweets, missing context, misleading keyword matches and scope changes.
- `evaluation/stance_ids.csv` preserves Fran Hsu's 22 reviewed teaching cases as post and reference IDs. Join them to the authorized post text and the **exact** reference record from the original corpus. Some teaching references fall outside this pilot registry. The separate 80-case prototype model comparison awaits manual labels.
- `evaluation/relevance.csv` preserves the prior provisional relevance examples and their review status. It does not serve as human gold.
- Before broader use, compare the home model's output with independently reviewed examples from each topic. Include misses, borderline cases, quotes, retweets, truncated text and both polarities. The existing discovery index is a lexical pilot. Measuring retrieval recall requires sampling posts outside that index as well.

## Seed sources

| Collection | Use in this package |
|---|---|
| Data Commons ClaimReview | 20 publisher-attributed seed records across the three topics. Reviews can cover several assertions, so retain the exact reviewed claim and publisher URL. |
| IDIR COVID-19 Facts | Three COVID seed records. The collection has debunkings and fact-only material. Only seed rows with a review URL are carried forward. |
| FakeCovid and PUBHEALTH | Broader discovery sources in the full corpus. FakeCovid uses source titles and includes multilingual material. PUBHEALTH covers many public health claims beyond COVID and requires topic and wording checks. |
| AVeriTeC and COVID-Fact | Useful for additional evidence and comparison. The full corpus marks AVeriTeC noncommercial and keeps COVID-Fact local while its license remains unresolved. |

Two original primary choices were replaced with shareable assertions from the same families. The mail-ballot seed is scoped to a California incident. The paid-protesters family seed concerns the alleged Louisville U-Haul link. Those seeds do not cover every proposition in their families. The supported vaccine-autism reference and mostly supported ivermectin approval reference are controls. The latter concerns U.S. drug approval, a different proposition from ivermectin curing COVID-19. See `sources/` for source terms, attribution and provenance.
