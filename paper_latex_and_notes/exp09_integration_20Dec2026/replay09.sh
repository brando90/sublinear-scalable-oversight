#!/bin/bash
# Local reproduction from frozen sources. Leave every live experiment file untouched.
set -euo pipefail
cd "$(dirname "$0")/../.."
snapshot=a6226a547f747ec91238b8416f2b7a191eb95417
cache=paper_latex_and_notes/exp09_integration_20Dec2026/logs/.cache
mkdir -p "$cache"
work=$(mktemp -d "$cache/replay09.XXXXXX")
echo "Replaying Study 09 from $snapshot"
git archive "$snapshot" 'experiments/0[2-5]_*/results/*' 'experiments/0[34]_*/scripts/*' \
    'experiments/07_*/scripts/*' 'experiments/07_*/results/input_provenance.json' \
    'experiments/09_*/PROTOCOL.md' 'experiments/09_*/scripts/*' 'experiments/09_*/results/inputs.json' |
    tar -xf - -C "$work"
export PYTHONDONTWRITEBYTECODE=1
study=$(echo experiments/09_*)
(
    cd "$work/$study"
    mkdir figures
    python3 -m scripts.run
    python3 -m scripts.figure
)
for file in results/{inputs,density,judges,controls,scaling}.json results/name_counts.csv figures/audit.png; do
    git show "$snapshot:$study/$file" | cmp - "$work/$study/$file"
    echo "Byte match: $file"
done
