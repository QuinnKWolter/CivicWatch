"""Create local inputs for the three-claim CivicWatch demonstration."""
import json
from pathlib import Path

from pipeline import jsonl

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT / "datasets/claims-corpus/refinement/local/pipeline"
COMPARISONS = {
    "vaccine_autism": ("Vaccination causes autism.", "COVID-19 vaccines cause male infertility."),
    "machines_flipping": (
        "Dominion voting machines changed votes for Trump into votes for Biden.",
        "Dominion lost its defamation lawsuits against Rudy Giuliani and Sidney Powell.",
    ),
    "floyd_staged": (
        "George Floyd’s death was staged.",
        "Piles of bricks were placed to provoke violence at protests over George Floyd’s death.",
    ),
}


def main():
    config_path = ROOT / "apps/web/src/lib/server/claim-trial.json"
    groups = json.loads(config_path.read_text(encoding="utf-8"))
    registry = json.loads((HERE / "registry.json").read_text(encoding="utf-8"))
    seeds = {row["family_id"]: row for row in registry["seeds"] if row["role"] == "primary"}
    ids = {case["id"] for group in groups for case in group["cases"]}
    posts = {row["tweet_id"]: row for row in jsonl(LOCAL / "candidates.jsonl") if row["tweet_id"] in ids}
    if ids - posts.keys():
        raise SystemExit("Some trial posts are missing from the prepared corpus")
    with (LOCAL / "showcase-input.jsonl").open("w", encoding="utf-8") as scans, (
        LOCAL / "showcase-relevance-input.jsonl"
    ).open("w", encoding="utf-8") as reviews:
        for group in groups:
            family = group["family"]
            for case in group["cases"]:
                post = posts[case["id"]]
                if family not in post["families"]:
                    raise SystemExit(f"Trial post {case['id']} is outside {family}")
                row = {**post, "families": [family], "variant_texts": {}}
                scans.write(json.dumps(row) + "\n")
            seed = seeds[family]
            assertion, distractor = COMPARISONS[family]
            comparison = {
                "id": family,
                "submitted": assertion,
                "reviews": [dict(seed, claim=seed["claim_text"]), {"claim": distractor}],
            }
            reviews.write(json.dumps(comparison) + "\n")


if __name__ == "__main__":
    main()
