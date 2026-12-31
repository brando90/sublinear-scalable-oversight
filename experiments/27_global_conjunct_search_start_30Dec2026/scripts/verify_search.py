"""Audit each replay and reconstruct task-level counts without trusting probe success."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path

from search import HERE, PREV, builder, digest, records
from verify_replay import check_controls
from verify_numbers import read, audited


def check_toys(folder):
    check_controls(folder)
    toys = read(folder/"toys.json")
    for name in ("valid", "bad", "legal"):
        u, p = (audited(toys[name + s]) for s in ("universal", "point"))
        assert {"different", "domain"} <= p and "expected" not in p
        assert ("drop" in u) == (name != "bad")
        assert ("intact" in u) == (name == "legal")
        assert ("violation" in p) == (name != "legal")


def outcome(u, p):
    point = {"violation", "domain", "different"} <= p
    assert not ("intact" in u and "reject" in p)
    assert "drop" not in u or {"outer", "retain"} <= u
    return point and {"outer", "drop"} <= u, point and "intact" in u, "reject" in p


def analyze(folder, repo=None):
    check_toys(folder)
    run = read(folder/"run.json")
    prev = read(PREV/"results/run.json")
    interrupted = run.get("interrupted", False)
    if interrupted:
        assert run["limit"] == 1080 and (folder/"timeout.txt").is_file()
    else:
        assert run["seconds"] <= 1080
    assert run["workers"] == run["lean_threads"] == 1
    assert (run["version"], run["manifest"]) == (prev["version"], prev["manifest"])
    assert len(run["groups"]) in ((0, 2, 4, 6, 8) if interrupted else (8,))
    for rec, old in zip(run["groups"], prev["groups"]):
        for key in ("group", "phase", "driver", "side"):
            assert rec[key] == old[key]
    plans = read(folder/"proposals.json")
    logs = json.loads(gzip.decompress((folder/"logs.json.gz").read_bytes()))
    assert list(plans) == list(logs)
    checkpoint = folder/"all_point_checkpoint.json.gz"
    if checkpoint.exists():
        points = json.loads(gzip.decompress(checkpoint.read_bytes()))
        assert set(logs) == set(points)
        assert all(v["point"] == points[k]["point"] for k, v in logs.items())
        assert sum("violation" in v["point"]["proved"] for v in logs.values()) == 350
    sources = {}
    if repo:
        raw, groups = builder(repo)
        assert raw == plans
        for (_, side), tasks in groups.items():
            sources[side] = {**sources.get(side, {}), **tasks}
    panel = {t["id"]: (t, known) for t, known in records(repo)}
    assert set(panel) == {k["task"] for k in plans.values()}
    assert len(panel) == 34 and sum(p[1] for p in panel.values()) == 5
    table, count, by_index = [], Counter(), Counter()
    for task, (meta, known) in panel.items():
        ids = [k for k in plans if plans[k]["task"] == task]
        assert ids == sorted(ids)
        assert all(1 <= plans[k]["index"] <= 3 and 1 <= plans[k]["slot"] <= 4 for k in ids)
        success, flags, rejects = [], [], []
        for key in ids:
            d = logs[key]
            assert key == f"{task}_i{d['index']}_c{d['slot']}"
            assert all(d[name] == v for name, v in plans[key].items())
            if "extraction" in d:
                count["extraction"] += 1
                continue
            if "point" not in d or "universal" not in d:
                assert interrupted
                count["incomplete"] += 1
                for side in ("point", "universal"):
                    if side in d:
                        proved = audited(d[side], sources[side][key] if repo else None)
                        if side == "point" and "reject" in proved:
                            rejects.append(key)
                continue
            assert "expected" not in d["point"]["attempted"]
            u, p = (audited(d[side], sources[side][key] if repo else None)
                    for side in ("universal", "point"))
            assert not ({"drop", "intact", "retain"} & u) or meta["supplied"]
            timed = any((d[s][phase] or {}).get("code") == 124
                        for s in ("universal", "point") for phase in ("probe", "replay"))
            count["timeout"] += int(timed)
            hit, flag, reject = outcome(u, p)
            if hit:
                success.append(key)
            if flag:
                flags.append(key)
            if reject:
                rejects.append(key)
        first = success[0] if success else ""
        if first:
            by_index[plans[first]["index"]] += 1
        row = dict(id=task, name=meta["signature"]["name"], known=known, slots=len(ids),
                   successes=len(success), first=first, hit=bool(success), flag=bool(flags),
                   reject=bool(rejects) and not flags, abstain=not (flags or rejects))
        table.append(row)
        count.update({k: int(v) for k, v in row.items() if type(v) in (int, bool)})
        count["recovered" if known else "new"] += int(row["hit"])
    assert count["slots"] == len(plans)
    assert count["hit"] == count["recovered"] + count["new"] == sum(by_index.values())
    assert count["flag"] + count["reject"] + count["abstain"] == 34

    def gate(key, limit):
        if interrupted:
            return "NOT_ESTABLISHED"
        return "SUPPORTED" if count[key] >= limit and not count["flag"] else "NOT_SUPPORTED"

    return dict(panel=50, eligible=len(panel), counts=dict(count),
                first_input={str(j): by_index[j] for j in range(1, 4)},
                H27a=gate("recovered", 3), H27b=gate("new", 5),
                logs_sha256=digest((folder/"logs.json.gz").read_bytes())), table


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE/"results")
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    summary, rows = analyze(args.out, args.repo)
    dst = io.StringIO()
    writer = csv.DictWriter(dst, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    for f, value in (("summary.json", json.dumps(summary, indent=2)+"\n"), ("tasks.csv", dst.getvalue())):
        if args.write:
            (args.out/f).write_text(value)
        else:
            assert value == (args.out/f).read_text()
    print(json.dumps(summary, indent=2))
