#!/usr/bin/env python3
"""Fetch and index Ronitt Rubinfeld's publicly linked Sublinear Time Algorithms course notes.

Caches binary downloads outside the Git repository in /tmp/rubinfeld_sublinear_cache/
and writes deterministic, verifiable provenance (URL, HTTP status, bytes, SHA-256,
pdftotext / TeX character counts, and verified headings) to:
  - sources/course_manifest.json
  - sources/extracted_lecture_index.md
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ACCESS_DATE = "12-14-2026"
CACHE_DIR = Path("/tmp/rubinfeld_sublinear_cache")
OUT_DIR = Path(__file__).resolve().parent

COURSES = [
    {
        "course_id": "MIT_6.5240_F26",
        "course_name": "MIT 6.5240 Sublinear Time Algorithms (Fall 2026)",
        "base_url": "https://people.csail.mit.edu/~ronitt/COURSE/F26/",
    },
    {
        "course_id": "TAU_0368.416701_F14",
        "course_name": "Tel Aviv University 0368.416701 Sublinear Time Algorithms (Fall 2014)",
        "base_url": "https://www.cs.tau.ac.il/~ronit/COURSES/F14sublin/",
    },
    {
        "course_id": "MIT_6.896_S07",
        "course_name": "MIT 6.896 Sublinear Time Algorithms (Spring 2006/2007 archive)",
        "base_url": "http://theory.csail.mit.edu/~ronitt/COURSE/S07/index.html",
    },
]

# Explicit curated file targets discovered from the course index pages so every
# lecture across all three courses is indexed reproducibly.
TARGETS: list[dict[str, Any]] = [
    # --- MIT 6.5240 Fall 2026 (22 lectures) ---
    {"course_id": "MIT_6.5240_F26", "lec": 1, "title": "Overview; Diameter of a point set; Estimating average degree", "rel_urls": ["Handouts/scribe1.pdf", "Handouts/F26lec1slides.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 2, "title": "Average degree (cont.); Connected components and MST weight", "rel_urls": ["Handouts/scribe2.pdf", "Handouts/F26lec2slides.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 3, "title": "Sublinear-time algorithm for coloring", "rel_urls": ["Handouts/scribe3.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 4, "title": "Finish coloring", "rel_urls": ["Handouts/scribe4.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 5, "title": "Design sublinear algorithm from distributed algorithms (Parnas-Ron)", "rel_urls": ["Handouts/scribe5.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 6, "title": "Local Computation Algorithm: Maximal Independent Set (MIS)", "rel_urls": ["Handouts/scribe6.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 7, "title": "Finish LCA for MIS", "rel_urls": ["Handouts/scribe7.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 8, "title": "Design sublinear algorithm from greedy algorithms; intro property testing", "rel_urls": ["Handouts/scribe8.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 9, "title": "Property testing for planar graphs (partition oracle)", "rel_urls": ["Handouts/scribe9.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 10, "title": "Finish partition oracle; Property testing for monotonicity", "rel_urls": ["Handouts/scribe10.pdf", "Handouts/F26lec10monotonicitytest.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 11, "title": "Monotonicity (cont.); Testing via implicit learning; L1 monotonicity", "rel_urls": ["Handouts/scribe11.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 12, "title": "Local Computation Algorithm (LCA) for Spanner", "rel_urls": ["Handouts/scribe12.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 13, "title": "Lower Bound via Yao's Principle", "rel_urls": ["Handouts/scribe13.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 14, "title": "Property Testing over Dense Graphs: Bipartiteness (handwritten only)", "rel_urls": ["Handouts/F26lec14densebipartite.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 15, "title": "Finish Property Testing over Dense Graphs: Bipartiteness (uses Lec 14 notes)", "rel_urls": []},
    {"course_id": "MIT_6.5240_F26", "lec": 16, "title": "Szemeredi's Regularity Lemma and Testing Triangle Freeness over Dense Graphs", "rel_urls": ["Handouts/scribe16.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 17, "title": "Lower bound for testing triangle freeness", "rel_urls": ["Handouts/scribe17.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 18, "title": "Testing distributions: uniformity", "rel_urls": ["Handouts/scribe18.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 19, "title": "Testing distributions: uniformity (cont., uses Lec 18 notes)", "rel_urls": []},
    {"course_id": "MIT_6.5240_F26", "lec": 20, "title": "Testing distributions: closeness", "rel_urls": ["Handouts/scribe20.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 21, "title": "Testing linearity (handwritten only)", "rel_urls": ["Handouts/fa26lec21lintest.pdf"]},
    {"course_id": "MIT_6.5240_F26", "lec": 22, "title": "Lower bound via communication complexity (handwritten only)", "rel_urls": ["Handouts/fa26lec22cclb.pdf"]},
    # --- TAU Fall 2014 (12 lectures, typed scribe notes) ---
    {"course_id": "TAU_0368.416701_F14", "lec": 1, "title": "Intro; Property testing; Diameter; Monotonicity; Element distinctness", "rel_urls": ["LECS/Lec01_scribes.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 2, "title": "Element distinctness; Testing properties of distributions (uniformity)", "rel_urls": ["LECS/lecture2scribe.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 3, "title": "More testing properties of distributions", "rel_urls": ["LECS/lec3scribe.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 4, "title": "Connected components; MST; Distributed computing vs. sublinear time", "rel_urls": ["LECS/scribe4.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 5, "title": "Approximating vertex cover and maximal matching", "rel_urls": ["LECS/lec5scribe1.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 6, "title": "Testing planarity via H-minor freeness; Approximating average degree", "rel_urls": ["LECS/lec6scribe.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 7, "title": "Lower bound techniques: Yao's method; Communication complexity vs. property testing", "rel_urls": ["LECS/lec7scribe.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 8, "title": "Property testing in dense graphs: bipartiteness", "rel_urls": ["LECS/lec8scribe.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 9, "title": "Property testing in dense graphs: triangle-freeness, Szemeredi regularity", "rel_urls": ["LECS/lec9scribe.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 10, "title": "Property testing in dense graphs: lower bound in epsilon", "rel_urls": ["LECS/lec10scribe.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 11, "title": "Testing boolean functions: Fourier basics; Testing linearity (BLR)", "rel_urls": ["LECS/lec11scribe.pdf"]},
    {"course_id": "TAU_0368.416701_F14", "lec": 12, "title": "Testing boolean functions: dictatorships; Testing approximate correctness of delegated computations", "rel_urls": ["LECS/lec12scribe.pdf"]},
    # --- MIT 6.896 Spring 2006/2007 (selected LaTeX sources covering distribution testing & entropy) ---
    {"course_id": "MIT_6.896_S07", "lec": 1, "title": "Introduction; Testing closeness of distributions", "rel_urls": ["l1.tex"]},
    {"course_id": "MIT_6.896_S07", "lec": 2, "title": "More testing closeness of distributions", "rel_urls": ["l2.tex"]},
    {"course_id": "MIT_6.896_S07", "lec": 3, "title": "Closeness in L1 distance; Testing monotone distributions", "rel_urls": ["l3.tex"]},
    {"course_id": "MIT_6.896_S07", "lec": 4, "title": "Testing properties of monotone distributions", "rel_urls": ["l4.tex"]},
    {"course_id": "MIT_6.896_S07", "lec": 7, "title": "Monotone distributions (finish); Estimating entropy", "rel_urls": ["l7.tex"]},
    {"course_id": "MIT_6.896_S07", "lec": 8, "title": "Estimating the number of distinct values", "rel_urls": ["l8.tex"]},
    {"course_id": "MIT_6.896_S07", "lec": 12, "title": "Formal definition of property testers; Dense graph bipartiteness", "rel_urls": ["l12.tex"]},
]


def fetch_url(url: str, dest: Path, timeout: int = 20) -> dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "sublinear-scalable-oversight-research-bot/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
            status = getattr(resp, "status", 200)
        dest.write_bytes(data)
        sha256 = hashlib.sha256(data).hexdigest()
        return {"http_status": status, "bytes": len(data), "sha256": sha256, "error": None}
    except urllib.error.HTTPError as e:
        return {"http_status": e.code, "bytes": 0, "sha256": None, "error": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"http_status": None, "bytes": 0, "sha256": None, "error": f"{type(e).__name__}: {e}"}


def extract_text(path: Path) -> str:
    if path.suffix.lower() == ".tex":
        return path.read_text(errors="replace")
    if path.suffix.lower() == ".pdf":
        proc = subprocess.run(
            ["pdftotext", str(path), "-"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout
    return ""


def extract_headings(text: str, is_tex: bool) -> list[str]:
    headings: list[str] = []
    if is_tex:
        for pat in (r"\\(?:sub)?section\*?\{([^}]{3,120})\}", r"\\begin\{(?:theorem|lemma|definition|claim)\}(?:\[([^\]]+)\])?"):
            for m in re.finditer(pat, text):
                val = (m.group(1) or "").strip()
                if val and val not in headings:
                    headings.append(re.sub(r"\s+", " ", val))
        return headings[:12]

    for line in text.splitlines():
        s = re.sub(r"\s+", " ", line).strip()
        if not s or len(s) < 6 or len(s) > 130:
            continue
        if re.match(r"^(?:[1-9](?:\.[0-9]+)?\s+[A-Z]|Theorem\b|Lemma\b|Definition\b|Proposition\b|Corollary\b|Claim\b|Algorithm\b)", s):
            if s not in headings:
                headings.append(s)
        if len(headings) >= 12:
            break
    return headings


def main() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    course_base = {c["course_id"]: c["base_url"] for c in COURSES}
    manifest_entries: list[dict[str, Any]] = []

    for item in TARGETS:
        cid = item["course_id"]
        base = course_base[cid]
        files_meta: list[dict[str, Any]] = []

        for rel in item["rel_urls"]:
            full_url = urllib.parse.urljoin(base, rel)
            safe_name = rel.replace("/", "_")
            dest = CACHE_DIR / cid / safe_name
            meta = fetch_url(full_url, dest)
            text = ""
            if meta["http_status"] == 200 and meta["bytes"] > 0:
                text = extract_text(dest)
            cleaned_len = len(text.strip())
            is_tex = dest.suffix.lower() == ".tex"
            headings = extract_headings(text, is_tex=is_tex) if cleaned_len > 0 else []
            status_label = (
                "ok_text"
                if meta["http_status"] == 200 and cleaned_len >= 100
                else ("image_only_scan" if meta["http_status"] == 200 else "fetch_failed")
            )
            files_meta.append(
                {
                    "rel_url": rel,
                    "url": full_url,
                    "accessed_date": ACCESS_DATE,
                    "http_status": meta["http_status"],
                    "bytes": meta["bytes"],
                    "sha256": meta["sha256"],
                    "status_label": status_label,
                    "text_extracted": cleaned_len >= 100,
                    "text_chars": cleaned_len,
                    "headings": headings,
                    "error": meta["error"],
                }
            )

        manifest_entries.append(
            {
                "course_id": cid,
                "lecture_num": item["lec"],
                "title": item["title"],
                "files": files_meta,
            }
        )

    total_files = sum(len(e["files"]) for e in manifest_entries)
    ok_http = sum(1 for e in manifest_entries for f in e["files"] if f["http_status"] == 200)
    ok_text = sum(1 for e in manifest_entries for f in e["files"] if f["text_extracted"])
    image_only = sum(1 for e in manifest_entries for f in e["files"] if f["status_label"] == "image_only_scan")

    manifest = {
        "accessed_date": ACCESS_DATE,
        "cache_dir": str(CACHE_DIR),
        "courses": COURSES,
        "summary": {
            "total_lecture_entries": len(manifest_entries),
            "total_files_attempted": total_files,
            "http_200_count": ok_http,
            "text_extracted_count": ok_text,
            "image_only_scan_count": image_only,
            "fetch_failed_count": total_files - ok_http,
        },
        "lectures": manifest_entries,
    }

    manifest_path = OUT_DIR / "course_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

    # Build concise Markdown index
    lines = [
        "# Extracted Lecture Index: Ronitt Rubinfeld Sublinear Time Algorithms",
        "",
        f"**Date accessed:** {ACCESS_DATE} (`America/Los_Angeles`)",
        f"**Summary:** {len(manifest_entries)} lecture entries indexed across 3 courses; "
        f"{ok_http}/{total_files} files returned HTTP 200; "
        f"{ok_text}/{total_files} yielded extracted text (`pdftotext` or `.tex`); "
        f"{image_only}/{total_files} were image-only scans (metadata recorded, no fabricated text).",
        "",
    ]

    for course in COURSES:
        cid = course["course_id"]
        lines.append(f"## {course['course_name']}")
        lines.append(f"- Source: <{course['base_url']}>")
        lines.append("")
        lines.append("| Lec | Topic | File(s) & Status | Verified Extracted Headings / Theorems |")
        lines.append("|---|---|---|---|")
        for entry in manifest_entries:
            if entry["course_id"] != cid:
                continue
            if not entry["files"]:
                lines.append(f"| {entry['lecture_num']} | {entry['title']} | *(reuses prior lecture notes)* | — |")
                continue
            f_parts = []
            h_parts = []
            for f in entry["files"]:
                name = Path(f["rel_url"]).name
                f_parts.append(f"[{name}]({f['url']}) (`{f['status_label']}`, {f['text_chars']} chars)")
                for h in f["headings"][:4]:
                    h_clean = h.replace("|", "\\|")
                    if h_clean not in h_parts:
                        h_parts.append(h_clean)
            headings_str = "; ".join(h_parts[:5]) if h_parts else "*(no extractable text — metadata only)*"
            lines.append(f"| {entry['lecture_num']} | {entry['title']} | {'<br>'.join(f_parts)} | {headings_str} |")
        lines.append("")

    (OUT_DIR / "extracted_lecture_index.md").write_text("\n".join(lines).rstrip() + "\n")
    print(json.dumps(manifest["summary"], indent=2))


if __name__ == "__main__":
    main()
