#!/bin/bash
# Build with fresh auxiliary files and keep each set of page renders locally.
set -euo pipefail
cd "$(dirname "$0")/../.."
report=paper_latex_and_notes/mega_tech_report
cache=paper_latex_and_notes/exp09_integration_20Dec2026/logs/.cache
mkdir -p "$cache"
out=$(mktemp -d "$PWD/$cache/build.XXXXXX")
name=mega_tech_report
(
    cd "$report"
    latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir="$out" "$name.tex" >"$out/compile.log" 2>&1 ||
        { tail -40 "$out/compile.log"; exit 1; }
)
log="$out/$name.log"
pdf="$out/$name.pdf"
grep -E 'This is pdfTeX|Output written' "$log"
if grep -Ei 'undefined (references|citations)|undefined on input|LaTeX Warning|multiply defined|overfull|underfull|missing character|Package .* Warning|rerun to get' "$log"; then
    echo "Inspect $log" >&2
    exit 1
fi
echo "No unresolved references, citations, missing glyphs, package warnings or box warnings."
pdftotext -layout "$pdf" "$out/text.txt"
if grep -F '??' "$out/text.txt"; then exit 1; fi
pdfinfo "$pdf" | grep -E '^(Pages:|Page size:|PDF version:)'
pdftoppm -png -r 92 "$pdf" "$out/page"
cp "$pdf" "$report/$name.pdf"
shasum -a 256 "$report/$name.pdf"
(cd "$out" && shasum -a 256 page-*.png)
