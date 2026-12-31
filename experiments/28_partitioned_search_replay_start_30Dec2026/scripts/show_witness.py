"""Inspect the first clean certificate of a task without another compiler run."""
import argparse
from pathlib import Path

from partition import HERE, OLD, builder, logs, read, render
from verify_partition import verify
from search import ORIGINAL, inputs_for
from verify_numbers import digest

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("task", nargs="?", default="verina_basic_29")
    ap.add_argument("--out", type=Path, help="write the two original replay inputs to a new directory")
    ap.add_argument("--folder", type=Path, default=HERE/"results")
    args = ap.parse_args()
    folder = args.folder
    _, rows = verify(folder, args.repo)
    row, = [r for r in rows if r["id"] == args.task]
    if not row["hit"]:
        ap.error("No full certificate on this task")
    key = row["first"]
    t, = [t for t in read(ORIGINAL/"inventory.json")["tasks"] if t["id"] == args.task]
    _, inputs = inputs_for(args.repo, t)
    old = logs(OLD/"logs.json.gz")[key]
    rerun = logs(folder/"universal.json.gz")
    print(key, row["name"], inputs[old["index"]-1], "->", old["alt"])
    sources = builder(args.repo)[1]
    if args.out:
        args.out.mkdir(exist_ok=False)
    for side in ("point", "universal"):
        rec = rerun[key] if side == "universal" and key in rerun else old[side]
        case, = [v[key] for (_, half), v in sources.items() if half == side and key in v]
        src = render(*case, rec["selected"])
        assert digest(src.encode()) == rec["replay"]["sha256"]
        assert rec["replay"]["code"] == 0
        print(side, rec["replay"]["sha256"])
        print(rec["replay"]["log"])
        if args.out:
            (args.out/(side+".lean")).write_text(src)
