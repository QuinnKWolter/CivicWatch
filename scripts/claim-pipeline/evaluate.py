"""Score synthetic smoke cases or a human-labeled JSONL file against results."""
import argparse
from collections import Counter
import json

from pipeline import jsonl


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expected")
    parser.add_argument("results")
    args = parser.parse_args()
    expected = list(jsonl(args.expected))
    actual = list(jsonl(args.results))
    by_id = {row["id"]: row for row in actual}
    ids = {row["id"] for row in expected}
    if len(ids) != len(expected) or len(by_id) != len(actual) or ids != by_id.keys():
        parser.error("Expected and actual sets must have the same unique IDs")
    hits, totals = Counter(), Counter()
    mismatches = []
    dimensions = ("presence", "stance", "direction", "relevance", "polarity")
    for row in expected:
        result = by_id[row["id"]]
        for key in dimensions:
            if key not in row or row[key] in (None, ""):
                continue
            totals[key] += 1
            if row[key] == result.get(key):
                hits[key] += 1
            else:
                mismatches.append({"id": row["id"], "dimension": key,
                                   "expected": row[key], "actual": result.get(key)})
    print(json.dumps({"scores": {key: {"correct": hits[key], "total": n} for key, n in totals.items()},
                      "mismatches": mismatches}, indent=2))


if __name__ == "__main__":
    main()
