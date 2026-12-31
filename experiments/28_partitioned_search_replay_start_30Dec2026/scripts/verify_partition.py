"""Merge only approved replayed halves, audit hashes and derive task transitions."""
import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path

from partition import HERE, OLD, builder, logs, read, targets
from verify_search import analyze, audited, check_toys, outcome


def verify(folder, repo=None):
    first, tasks = analyze(OLD, repo)
    assert first == read(OLD/"summary.json")
    check_toys(folder)
    run = read(folder/"run.json")
    base = read(OLD/"run.json")
    assert (run["version"], run["manifest"]) == (base["version"], base["manifest"])
    assert run["workers"] == run["lean_threads"] == 1 and run["seconds"] <= 1080
    old = logs(OLD/"logs.json.gz")
    ids = targets(old)
    fresh = logs(folder/"universal.json.gz")
    assert list(fresh) == ids[:run["completed"]]
    assert run["interrupted"] == (len(fresh) < len(ids))
    assert len(run["groups"]) == 2*((len(fresh)+29)//30)
    original_driver = base["groups"][0]["driver"]
    for i, r in enumerate(run["groups"]):
        assert r["offset"] == i//2*30 and r["phase"] == ("probe", "replay")[i%2]
        assert r["group"] == "Lean" and r["driver"] == original_driver
        assert r["size"] <= 30 and (i%2 or r["size"] == min(30, 298-r["offset"]))
    sources = builder(repo)[1]["Lean", "universal"] if repo else {}
    if repo:
        assert list(sources) == ids
    for k, v in fresh.items():
        assert v["attempted"] == old[k]["universal"]["attempted"]
        assert v["probe"]["sha256"] == old[k]["universal"]["probe"]["sha256"]
        audited(v, sources.get(k))
    counts = Counter()
    pairs, index, table = Counter(), Counter(), []
    for task in tasks:
        label, known = task["id"], task["known"]
        successes, flags, refuted = [], [], []
        for k, row in old.items():
            if row["task"] != label or "extraction" in row:
                continue
            if not {"point", "universal"} <= row.keys():
                assert base.get("interrupted") and k not in ids
                if "point" in row and "reject" in audited(row["point"]):
                    refuted.append(k)
                continue
            u = fresh.get(k, row["universal"])
            p = row["point"]
            if k in ids:
                counts["unresolved"] += int(any((u[op] or {}).get("code") == 124
                                                for op in ("probe", "replay")))
            hit, flag, reject = outcome(audited(u), audited(p))
            if hit:
                successes.append(k)
            if flag:
                flags.append(k)
            if reject:
                refuted.append(k)
        first_hit = successes[0] if successes else ""
        if first_hit:
            index[old[first_hit]["index"]] += 1
        now = bool(successes)
        pairs[str(int(task["hit"])) + str(int(now))] += 1
        current = dict(id=label, name=task["name"], known=known, previous=task["hit"], hit=now,
                       first=first_hit, successes=len(successes), slots=task["slots"], flag=bool(flags),
                       reject=bool(refuted) and not flags, abstain=not (flags or refuted))
        table.append(current)
        counts.update({k: int(v) for k, v in current.items() if type(v) in (int, bool)})
        counts["recovered" if known else "new"] += int(now)
    assert counts["slots"] == 382 and counts["known"] == 5
    assert counts["previous"] == first["counts"]["hit"]
    assert counts["reject"] + counts["flag"] + counts["abstain"] == len(tasks) == 34
    assert counts["hit"] == counts["recovered"] + counts["new"] == sum(index.values())
    assert 298-len(fresh) <= counts["unresolved"] <= 298

    def gate(value):
        if run["interrupted"]:
            return "NOT_ESTABLISHED"
        return "SUPPORTED" if value else "NOT_SUPPORTED"

    return dict(panel=50, eligible=34, attempts=len(fresh), counts=dict(counts),
                pairs={k: pairs[k] for k in ("00", "01", "10", "11")},
                first_input={str(j): index[j] for j in range(1, 4)},
                H28a=gate(not counts["unresolved"] and not any(g["code"] for g in run["groups"])),
                H28b=gate(counts["recovered"] >= 3 and counts["new"] >= 5 and not counts["flag"])), table


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE/"results")
    ap.add_argument("--repo", type=Path)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    summary, rows = verify(args.out, args.repo)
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
