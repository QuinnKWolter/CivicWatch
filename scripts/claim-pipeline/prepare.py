"""Prepare the versioned starter registry and the local tweet review index."""
import argparse
import csv
import io
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CORPUS = ROOT / "datasets/claims-corpus/refinement"
PROTOTYPES = ROOT / "group_prototypes"


def source(archive, member):
    with ZipFile(PROTOTYPES / archive) as file:
        return file.read(member).decode("utf-8-sig")


def prepare():
    release = "civicwatch-claims-corpus-v1.1"
    records = {}
    with ZipFile(PROTOTYPES / f"{release}.zip") as file:
        with file.open(f"{release}/records.jsonl") as stream:
            for line in stream:
                row = json.loads(line)
                records[row["record_id"]] = row
    families = json.loads(source(f"{release}.zip", f"{release}/refinement/family_reference_cards.json"))
    stance = "stance_share_v1.zip"
    choices = list(csv.DictReader(io.StringIO(source(stance, "stance_share_v1/data/chosen_references.csv"))))
    fields = ("record_id", "claim_id", "claim_text", "dataset", "source_locator", "rating_original",
              "assessment", "claim_date", "review_date", "publisher", "review_url", "license")
    # Substitute distributable, contemporary assertions for two primary choices.
    alternate = {
        "r_896d17c2d66010c9573faeaa": "r_0ed51e61b181a6dd6580b0cf",
        "r_b8ac357ce9d7c90f40ff89b5": "r_da318ed8764821ae1d519bd9",
    }
    seeds = []
    for choice in choices:
        row = records[alternate.get(choice["record_id"], choice["record_id"])]
        if not row["review_url"] or row["distribution_tier"] != "shareable" or any(
            "quarantine" in flag for flag in row["quality_flags"]
        ):
            continue
        seeds.append({key: row[key] for key in fields} | {
            "family_id": choice["family_id"], "role": choice["role"], "approval": "pilot",
        })
    target_families = {seed["family_id"] for seed in seeds}
    registry = {"release": release, "seeds": seeds, "families": [
        {key: family[key] for key in ("family_id", "topic", "label", "scope_notes")}
        for family in families if family["family_id"] in target_families
    ]}
    (HERE / "registry.json").write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    evaluation = HERE / "evaluation"
    evaluation.mkdir(exist_ok=True)
    (evaluation / "relevance.csv").write_text(source(f"{release}.zip", f"{release}/refinement/factcheck_relevance_examples.csv"))
    teaching = list(csv.DictReader(io.StringIO(source(
        stance, "stance_share_v1/data/teaching_cases_reviewed_IDS_ONLY.csv"
    ))))
    # Keep labels and join keys only. Review rationales can contain post excerpts.
    keep = [key for key in ("post_id", "target_record_id", "family_id", "stance", "case_type") if key in teaching[0]]
    with (evaluation / "stance_ids.csv").open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=keep, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(teaching)
    output = CORPUS / "local/pipeline"
    output.mkdir(exist_ok=True)
    source_index = CORPUS / "local/candidate_post_index.jsonl"
    if not source_index.exists():
        return
    counts = Counter()
    earlier = set()
    teaching_posts = {row["post_id"] for row in teaching}
    matched_teaching = {}
    raw_presence = source("presence-matcher 1.zip", "presence-matcher/output/presence_results_all.csv")
    for match in csv.DictReader(io.StringIO(raw_presence)):
        post_key = f"tweet:{match['tweet_id']}" if match["tweet_id"] else match["post_id"]
        if post_key and match["presence"] == "present":
            earlier.add((post_key, match["family_id"]))
    temporary = output / ".candidates.jsonl.tmp"
    with source_index.open(encoding="utf-8") as rows, temporary.open("w", encoding="utf-8") as candidates:
        for line in rows:
            post = json.loads(line)
            for key in (post["tweet_id"], post["post_key"]):
                if key in teaching_posts:
                    matched_teaching[key] = post["text"]
            families = sorted(set(post["families"]) & target_families)
            if not families:
                continue
            fields = ("post_key", "tweet_id", "created_at", "text", "lid", "raw_row_ids",
                      "variant_texts", "has_truncation_marker", "lids")
            candidate = {field: post.get(field) for field in fields}
            candidate["families"] = families
            candidate["signal_families"] = post["signal_families"]
            candidate["prototype_presence_families"] = [
                family for family in families if (post["post_key"], family) in earlier
            ]
            candidates.write(json.dumps(candidate, ensure_ascii=False) + "\n")
            counts.update(families)
    temporary.replace(output / "candidates.jsonl")
    teaching_source = CORPUS / "local/provisional_teaching_cases_WITH_TEXT.csv"
    if teaching_source.exists():
        with teaching_source.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["tweet_id"] in teaching_posts and row["post_text"]:
                    matched_teaching[row["tweet_id"]] = row["post_text"]
    with (output / "stance-teaching.jsonl").open("w", encoding="utf-8") as stream:
        for index, item in enumerate(teaching, 1):
            post_id, record_id = item["post_id"], item["target_record_id"]
            if post_id not in matched_teaching or record_id not in records:
                continue
            sample = {"id": f"stance_{index:02d}", "post_id": post_id, "record_id": record_id,
                      "text": matched_teaching[post_id], "reference": records[record_id]["claim_text"],
                      "stance": item["stance"]}
            stream.write(json.dumps(sample, ensure_ascii=False) + "\n")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    prepare()
