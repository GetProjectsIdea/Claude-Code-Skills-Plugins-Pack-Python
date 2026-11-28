#!/usr/bin/env python3
"""Score a README.md against a checklist of sections examiners and recruiters look for.

Standard library only. Usage: python3 readme_check.py README.md [--json]
Exit code 0 when the score is at least --min (default 0), otherwise 1.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# key: (points, label, regex searched in headings, regex searched in body or None)
CHECKS = {
    "title": (10, "Project title (# heading)", None, r"^#\s+\S"),
    "description": (10, "One-paragraph description", None, None),
    "features": (10, "Features section", r"feature|highlights|what it does", None),
    "tech_stack": (10, "Tech stack / built with", r"tech|stack|built with|requirements|prerequisites", None),
    "install": (15, "Installation steps", r"install|setup|getting started|quick ?start", None),
    "usage": (15, "Usage / how to run", r"usage|run|how to use|demo", None),
    "code_block": (10, "At least one command in a code block", None, r"```"),
    "screenshot": (5, "Screenshot or demo image", None, r"!\[[^\]]*\]\([^)]+\)|<img\s"),
    "tests": (5, "How to run tests", r"test", r"pytest|npm test|unittest"),
    "license": (10, "License", r"licen[cs]e", r"\bMIT\b|Apache|GPL"),
}


def headings(text: str) -> list[str]:
    return [m.group(1).strip().lower() for m in re.finditer(r"^#{2,6}\s+(.+)$", text, re.M)]


def has_description(text: str) -> bool:
    body = re.sub(r"```.*?```", "", text, flags=re.S)
    for block in re.split(r"\n\s*\n", body):
        block = block.strip()
        if block and not block.startswith(("#", "!", "[", "<", "|", "-", "*", ">")) and len(block.split()) >= 12:
            return True
    return False


def score(text: str) -> dict:
    hs = headings(text)
    found, missing = [], []
    total = 0
    for key, (pts, label, hre, bre) in CHECKS.items():
        if key == "description":
            ok = has_description(text)
        else:
            ok = bool(hre and any(re.search(hre, h) for h in hs)) or bool(bre and re.search(bre, text, re.M | re.I))
        (found if ok else missing).append({"key": key, "label": label, "points": pts})
        total += pts if ok else 0
    return {"score": total, "max": sum(c[0] for c in CHECKS.values()), "found": found, "missing": missing}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Score a README.md")
    ap.add_argument("readme", nargs="?", default="README.md")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--min", type=int, default=0)
    a = ap.parse_args(argv)
    p = Path(a.readme)
    if not p.exists():
        print(f"error: {p} not found", file=sys.stderr)
        return 2
    r = score(p.read_text(encoding="utf-8", errors="ignore"))
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print(f"README score: {r['score']}/{r['max']}")
        for m in r["missing"]:
            print(f"  missing (-{m['points']}): {m['label']}")
        if not r["missing"]:
            print("  all checklist sections present")
    return 0 if r["score"] >= a.min else 1


if __name__ == "__main__":
    raise SystemExit(main())
