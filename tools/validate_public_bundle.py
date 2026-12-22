#!/usr/bin/env python3
"""Fail the public deploy if development-only material enters the bundle."""
import json
import re
import sys
from pathlib import Path

bundle = Path(sys.argv[1]).resolve()
report = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
paths = [row["path"] for row in report["files"]]
errors = []

def check(label, matches):
    if matches:
        errors.append(f"{label}: {matches[:20]}")

check("development directories", [p for p in paths if p.split("/")[0] in {"docs", "tools", ".github", ".claude"}])
check("debug module", [p for p in paths if "admin-tools" in p])
check("late field modules", [p for p in paths if re.match(r"field/(?:b[345]-|f3-|field-3d-b[345])", p)])
check("documents/scripts/logs", [p for p in paths if p.lower().endswith((".md", ".py", ".log")) or p.rsplit("/", 1)[-1] == ".gitignore"])
check("imperial art", [p for p in paths if "131.2" in p])
check("excluded maou icons", [p for p in paths if Path(p).name.lower() in {"maou_crystal.webp", "maou_horn.webp"}])
audio = [p for p in paths if p.lower().endswith((".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac", ".opus", ".aiff", ".webm"))]
if len(audio) != 42:
    errors.append(f"audio count: expected 42, got {len(audio)}")
for required in ("index.html", "script.js", "release-scope.js"):
    if required not in paths:
        errors.append(f"missing required file: {required}")
index = (bundle / "index.html").read_text(encoding="utf-8")
for forbidden in ("admin-tools.js", "field/f3-city-v3-layout.js"):
    if forbidden in index:
        errors.append(f"public index still references {forbidden}")
actual = sorted(str(p.relative_to(bundle)) for p in bundle.rglob("*") if p.is_file())
if actual != sorted(paths):
    errors.append("bundle files differ from extraction report")
total = report["included_bytes"]
if total > 950 * 1024 * 1024:
    errors.append(f"bundle too large for GitHub Pages: {total} bytes")

print(json.dumps({
    "files": len(paths),
    "bytes": total,
    "audio_files": len(audio),
    "maou_icons": [p for p in paths if "maou_" in p],
    "errors": errors,
}, ensure_ascii=False, indent=2))
raise SystemExit(1 if errors else 0)
