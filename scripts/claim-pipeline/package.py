"""Build the transferable CivicWatch runner with IDs, or add a selected text subset."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from pipeline import jsonl, subset

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT / "datasets/claims-corpus/refinement/local/pipeline"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--candidates", type=Path, default=LOCAL / "candidates.jsonl")
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--include-text", action="store_true")
    args = parser.parse_args()
    if args.include_text and not args.selection:
        parser.error("--include-text requires an explicit --selection JSON file")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as folder:
        temp = Path(folder)
        members = {name: HERE / name for name in ("pipeline.py", "evaluate.py", "registry.json", "README.md")}
        for directory in ("evaluation", "sources"):
            for path in sorted((HERE / directory).iterdir()):
                if path.is_file():
                    members[f"{directory}/{path.name}"] = path
        if args.candidates.is_file():
            index = temp / "prototype-post-ids.jsonl"
            with index.open("w", encoding="utf-8") as stream:
                for post in jsonl(args.candidates):
                    if post["prototype_presence_families"]:
                        keys = ("post_key", "tweet_id", "created_at", "raw_row_ids", "prototype_presence_families")
                        stream.write(json.dumps({key: post[key] for key in keys}) + "\n")
            members["data/prototype-post-ids.jsonl"] = index
        if args.selection:
            selected = temp / "selected-posts.jsonl"
            subset(argparse.Namespace(input=args.candidates, selection=args.selection, output=selected,
                                      include_text=args.include_text))
            name = "selected-posts-with-text.jsonl" if args.include_text else "selected-post-ids.jsonl"
            members[f"data/{name}"] = selected
        with ZipFile(args.output, "w", compression=ZIP_DEFLATED) as archive:
            for name, path in sorted(members.items()):
                archive.write(path, name)
            archive.writestr("CHECKSUMS.sha256", "".join(
                f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}\n"
                for name, path in sorted(members.items())
            ))
    print(args.output.resolve())


if __name__ == "__main__":
    main()
