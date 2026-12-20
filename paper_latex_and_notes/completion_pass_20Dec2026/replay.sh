#!/usr/bin/env bash
# Run from the project root. Keep the replay separate from the working studies.
set -euo pipefail
base=526da3a7e5e68f608b21afe81dbbaf23548604da
logs="$PWD/paper_latex_and_notes/completion_pass_20Dec2026/logs"
mkdir -p "$logs/.cache"
work=$(mktemp -d "$logs/.cache/replay.XXXXXX")
git archive "$base" -- experiments | tar -x -C "$work"
cd "$work"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg MPLCONFIGDIR="$work/mpl"
export VERIBENCH_DATASET=/Users/brandomiranda/veribench/veribench_dataset
anarres="${ANARRES_ROOT:-$HOME/anarres-readonly}"
test "$(git -C "$anarres" rev-parse HEAD)" = 67e10457d40edca9efaaf5673f31fb3a83523ce0
echo "Replaying $base with Anarres $(git -C "$anarres" rev-parse HEAD)"
python3 - <<'PY'
import hashlib, json, os, platform
from pathlib import Path
import matplotlib, numpy, scipy
print(platform.python_version(), platform.machine(), numpy.__version__, scipy.__version__, matplotlib.__version__)
def receipt(glob):
    return json.loads(next(Path('experiments').glob(glob)).read_text())
for item in receipt('02_*/results/input_provenance.json')['read_only_files']:
    assert hashlib.sha256(Path(item['path']).read_bytes()).hexdigest() == item['sha256']
for item in receipt('04_*/results/exp04*.json')['prototype_b']['tasks']:
    path = Path(os.environ['VERIBENCH_DATASET']) / 'py_src' / item['file']
    assert hashlib.sha256(path.read_text().encode()).hexdigest() == item['sha256']
print('Judge inputs and Python task hashes verified')
paths = sorted(p for d in ('results', 'figures') for p in Path('experiments').glob(f'0[1-8]_*/{d}/*')
               if p.is_file() and not p.name.startswith('lean') and
               not (p.parts[1].startswith('06_') and p.name == 'input_provenance.json'))
Path('before.json').write_text(json.dumps({str(p): [p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()] for p in paths}))
PY
set -x
python3 -B experiments/01_*/scripts/run_numeric_and_sim.py
python3 -B experiments/02_*/scripts/run_empirical_dt.py
python3 -B experiments/03_*/scripts/run_exp03_spec_dependency_dt.py
python3 -B experiments/04_*/scripts/run_exp04_spec_witness_amplification.py
python3 -B experiments/05_*/scripts/run_exp05_correlated_and_dist_shift.py
python3 -B experiments/06_*/scripts/run.py --root "$anarres"
python3 -B experiments/06_*/scripts/plot.py
python3 -B experiments/07_*/scripts/run.py
python3 -B experiments/07_*/scripts/plot.py
python3 -B experiments/08_*/scripts/run08.py --root "$anarres"
python3 -B experiments/08_*/scripts/figures08.py
set +x
python3 - <<'PY'
import hashlib, json
from pathlib import Path
before = json.loads(Path('before.json').read_text())
errors = []
for path, (mtime, digest) in before.items():
    p = Path(path)
    actual = hashlib.sha256(p.read_bytes()).hexdigest()
    status = 'unchanged timestamp' if p.stat().st_mtime_ns == mtime else 'match' if digest == actual else 'different'
    print(status, actual, p.parts[1][:2], p.name)
    if status != 'match':
        errors.append(path)
if errors:
    raise SystemExit(f'Check {errors}')
print(f'{len(before)} regenerated files match the archived bytes.')
PY
