#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
cd "$here/../../lean"
module=SublinearOversight/JudgeAwareAudit.lean
(
    lean --version
    shasum -a 256 "$module"
    lake build
    lake build SublinearOversight.JudgeAwareAudit
) 2>&1 | tee "$here/logs/builds.txt"
args=()
for decl in rate_mono upper signal_reversal impossible_95 witness_reversal \
            decision_cover selective_sound witness_selective; do
    args+=(--decl "SublinearOversight.JudgeAwareAudit.$decl")
done
python3 "$HOME/agents-config/skills/proof-lean-numeric/scripts/lean_check.py" \
    --project . --file "$module" "${args[@]}" > "$here/results/lean_check.json"
