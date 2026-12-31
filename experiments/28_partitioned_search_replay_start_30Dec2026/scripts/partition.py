"""Recover one specific timed-out proof side. Never overwrite Study 27."""
import argparse
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parents[1]
PREVIOUS, = HERE.parent.glob("27_*")
sys.path.insert(0, str(PREVIOUS/"scripts"))
from search import builder, digest, dump, evaluate, render, toy, write_logs

OLD = PREVIOUS/"results"


def read(path):
    return json.loads(path.read_text())


def logs(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def targets(old):
    # Identify this group by the pre-timeout point checkpoint. An unrelated
    # Mathlib timeout or missing proof side cannot change the replay targets.
    first = set(initial_group())
    result = [k for k, row in old.items() if k in first
              and row["universal"]["probe"]["code"] == 124
              and row["point"]["probe"]["code"] != 124]
    assert len(result) == 298
    return result


def initial_group():
    return [k for k, v in logs(OLD/"lean_point_checkpoint.json.gz").items() if "point" in v]


def main():
    ap = argparse.ArgumentParser()
    for name in ("repo", "build", "out"):
        ap.add_argument(name, type=Path)
    a = ap.parse_args()
    build, out = a.build.resolve(), a.out
    out.mkdir(exist_ok=True, parents=True)
    assert not (out/"run.json").exists()
    start = time.monotonic()
    stamp = datetime.now(timezone.utc).isoformat()
    stop = start+1078
    version = subprocess.check_output(["lean", "--version"], cwd=build, text=True).strip()
    assert version == read(OLD/"run.json")["version"]
    assert (a.repo/"lake-manifest.json").read_bytes() == (build/"lake-manifest.json").read_bytes()
    env = dict(os.environ, LEAN_PATH=subprocess.check_output(
        ["lake", "env", "printenv", "LEAN_PATH"], cwd=build, text=True).strip())
    toy(build, env, out, stop)
    source = logs(OLD/"logs.json.gz")
    ids = targets(source)
    raw, groups = builder(a.repo)
    assert raw == read(OLD/"proposals.json")
    trials = groups["Lean", "universal"]
    assert list(trials) == ids
    for key, (prefix, goals) in trials.items():
        assert digest(render(prefix, goals, goals).encode()) == source[key]["universal"]["probe"]["sha256"]
    checks, runs = {}, []

    def save():
        write_logs(out/"universal.json.gz", checks)
        dump(out/"run.json", dict(start=stamp, seconds=round(time.monotonic()-start, 3),
                                  version=version, groups=runs, workers=1, lean_threads=1,
                                  manifest=digest((build/"lake-manifest.json").read_bytes()),
                                  completed=len(checks), interrupted=len(checks) < len(ids)))

    save()
    for lower in range(0, len(ids), 30):
        group = {k: trials[k] for k in ids[lower:lower+30]}
        try:
            data, phases = evaluate(build, env, "Lean", group, stop)
        except TimeoutError:
            break
        checks.update(data)
        runs.extend(dict(offset=lower, **s) for s in phases)
        save()
        print(len(checks), "of", len(ids), "processed", [p["seconds"] for p in phases], flush=True)


if __name__ == "__main__":
    main()
