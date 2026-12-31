"""Freeze the panel from immutable VERINA Git blobs. No Lean evaluation here."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]
REV = "75c46698739ae00e81c46e973971e1bc61eaf461"
TREE = "708c1461a4a6d4fe8b23efef4464d100642b3e09"


def digest(data):
    return sha256(data).hexdigest()


def supplied(src):
    found = re.search(r"@start proof\s*\n(.*?)\s*-- !benchmark @end proof\b", src, re.S)
    return bool(found and found[1].strip() and not re.search(r"\b(?:sorry|admit)\b", found[1]))


def freeze(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    assert git("rev-parse", REV + ":datasets/verina").decode().strip() == TREE
    ids = git("ls-tree", "-d", "--name-only", TREE).decode().splitlines()
    # One batch avoids hundreds of subprocesses and ignores local changes.
    paths = [(i, f) for i in ids for f in ("task.lean", "task.json", "test.json")]
    blobs = {}
    req = "".join(f"{TREE}:{i}/{f}\n" for i, f in paths)
    stream = subprocess.check_output(["git", "-C", str(repo), "cat-file", "--batch"],
                                     input=req.encode())
    for key in paths:
        header, _, stream = stream.partition(b"\n")
        if header.endswith(b" missing"):
            continue
        size = int(header.split()[-1])
        blobs[key], stream = stream[:size], stream[size+1:]
    assert not stream
    records = []
    for i in ids:
        sig = json.loads(blobs.get((i, "task.json"), b"{}")).get("signature", {})
        records.append(dict(id=i, signature=sig,
                            supplied=supplied(blobs.get((i, "task.lean"), b"").decode()),
                            sha256={f: digest(data) for (task, f), data in blobs.items() if task == i}))
    records.sort(key=lambda r: (not r["supplied"], digest(("oversight24/"+r["id"]).encode())))
    chosen, names = [], set()
    for r in records:
        name = r["signature"].get("name", r["id"])
        if name in names:
            continue
        names.add(name)
        chosen.append(r)
        if len(chosen) == 50:
            break
    assert len(chosen) == 50
    return dict(revision=REV, tree=TREE, population=len(ids), tasks=chosen)


if __name__ == "__main__":
    panel = freeze(sys.argv[1])
    out = HERE / "inventory.json"
    if out.exists():
        assert json.loads(out.read_text()) == panel, "Frozen inventory mismatch"
    else:
        out.write_text(json.dumps(panel, ensure_ascii=False, indent=2) + "\n")
    print(len(panel["tasks"]), "selected from", panel["population"], digest(out.read_bytes()))
