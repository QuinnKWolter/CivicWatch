"""Build the local Claims graph from reviewed corpus posts and a PostgreSQL dump."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from pipeline import jsonl
HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[1] / "datasets/claims-corpus/refinement/local/pipeline"

# Direct corrections take the debunk lane. Reports and reposts share the mention lane.
SELECTION = {
    "vaccine_autism": {
        "debunk": "1631123740376584192 1857446346774499600 1238139334814924800 1388617391802781696 1387530859775942656 1424057920711368704",
        "neutral": "1219121957112696832 1219025378846609408 1218968646719959040 1213538338449305600 1670443706841702400 1670557636566323200 1217659112390922240",
    },
    "machines_flipping": {
        "debunk": "1382790263739801600 1329732134811152384 1354426446354124800",
        "neutral": "1335090206882426880 1324904112736120832 1337841467184664576 1330166426062163968 1388312441889693696",
    },
    "floyd_staged": {
        "debunk": "1268605953647263744 1268700986983493632 1268738052387680256",
        "neutral": "1268654674678296576 1268888468991729664 1269697522567544832",
    },
}
TITLES = {
    "vaccine_autism": ("COVID-19 and vaccines", "Vaccines cause autism", "Vaccines and autism"),
    "machines_flipping": ("Elections and January 6", "Dominion machines switched votes from Trump to Biden", "Dominion voting machines"),
    "floyd_staged": ("Black Lives Matter and civil rights", "George Floyd’s death was staged", "George Floyd conspiracy claim"),
}


def legislators(dump, ids):
    result = {}
    columns = None
    with subprocess.Popen(
        ["pg_restore", "--data-only", "--table=legislators", "-f", "-", str(dump)],
        stdout=subprocess.PIPE, text=True, encoding="utf-8"
    ) as process:
        for line in process.stdout:
            if line.startswith("COPY public.legislators ("):
                columns = line.split("(", 1)[1].split(")", 1)[0].split(", ")
            elif line.rstrip("\n") == r"\.":
                columns = None
            elif columns:
                row = dict(zip(columns, line.rstrip("\n").split("\t"), strict=True))
                if row["lid"] in ids:
                    result[row["lid"]] = {
                        key: None if row[key] == r"\N" else row[key]
                        for key in ("lid", "name", "party", "state", "chamber")
                    } | {"synthetic": False}
        if process.wait():
            raise SystemExit("Could not export legislator metadata from the dump")
    missing = ids - result.keys()
    if missing:
        raise SystemExit(f"Missing legislator IDs: {', '.join(sorted(missing))}")
    return list(result.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path)
    args = parser.parse_args()
    selected = {tweet: (family, stance) for family, labels in SELECTION.items()
                for stance, tweets in labels.items() for tweet in tweets.split()}
    seeds = json.loads((HERE / "registry.json").read_text())["seeds"]
    posts = []
    for row in jsonl(LOCAL / "candidates.jsonl"):
        tweet = row["tweet_id"]
        if tweet not in selected:
            continue
        family, stance = selected[tweet]
        if family not in row["families"] or row["lids"] != [row["lid"]] or not row["created_at"]:
            raise SystemExit(f"Cannot verify family, date or unique author for post {tweet}")
        match = re.match(r"^RT\s+(@\w+)\s*:", row["text"], re.I)
        posts.append({
            "postId": tweet, "lid": row["lid"], "clusterId": family, "date": row["created_at"],
            "text": row["text"], "stance": stance, "isRetweet": bool(match),
            "retweetOf": match[1] if match else None, "synthetic": False,
        })
    if {post["postId"] for post in posts} != selected.keys() or len(posts) != len(selected):
        raise SystemExit("The corpus is missing trial posts or has duplicate IDs")
    clusters = []
    for family, (topic, title, short) in TITLES.items():
        seed = next(r for r in seeds if r["family_id"] == family and r["role"] == "primary")
        check = {
            "id": seed["record_id"], "claim": seed["claim_text"], "claimant": None,
            "claimDate": seed["claim_date"], "reviewDate": seed["review_date"],
            "publisher": seed["publisher"], "rating": seed["rating_original"],
            "ratingNorm": "false" if seed["assessment"] == "refuted" else seed["assessment"],
            "url": seed["review_url"],
        }
        clusters.append(dict(clusterId=family, topic=topic, label=title, shortLabel=short, factChecks=[check]))
    people = legislators(args.dump, {post["lid"] for post in posts})
    output = LOCAL / "claim-network.json"
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(dict(clusters=clusters, legislators=people, posts=posts),
                                    ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(output)
    print(f"{len(clusters)} claims, {len(people)} legislators, {len(posts)} posts")


if __name__ == "__main__":
    main()
