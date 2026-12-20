#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
cd "$here/../../lean"
(lean --version && lake build && lake build SublinearOversight.RealDefectAudit) 2>&1 | tee "$here/logs/builds.txt"
args=()
for decl in flags covered_detected single_owner partition_read_floor witness_group witness_floor passReads scan_iff index_cost index_budget witness_index; do
    args+=(--decl "SublinearOversight.RealDefectAudit.$decl")
done
python3 "$HOME/agents-config/skills/proof-lean-numeric/scripts/lean_check.py" \
    --project . --file SublinearOversight/RealDefectAudit.lean "${args[@]}" > "$here/results/lean_check.json"
