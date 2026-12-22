#!/usr/bin/env python3
"""Restore a Pages tar using the public-only allowlist, no source checkout."""
import argparse
import hashlib
import json
import sys
import tarfile
from pathlib import Path, PurePosixPath
from build_public_6f_bundle import allowed
from build_runtime_bundle import MAX_FILES, MAX_FILE

def restore(archive, output, report, source):
    output = Path(output)
    if output.exists() or Path(report).exists():
        raise ValueError("output/report must not exist")
    output.mkdir()
    entries = []
    seen = set()
    total = 0
    with tarfile.open(archive, "r:*") as src:
        for item in src:
            p = PurePosixPath(item.name)
            if p.is_absolute() or ".." in p.parts or "\\" in item.name:
                raise ValueError("unsafe tar path")
            path = p.as_posix()
            if item.isdir():
                continue
            if not item.isfile() or path in seen or item.size > MAX_FILE:
                raise ValueError("invalid tar member: " + path)
            seen.add(path)
            if path == ".nojekyll":
                if item.size != 0:
                    raise ValueError("invalid .nojekyll")
                continue
            if not allowed(path):
                raise ValueError("non-public path: " + path)
            total += item.size
            if len(entries) >= MAX_FILES or total > 950 * 1024 * 1024:
                raise ValueError("bundle limit")
            dst = output / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            data = src.extractfile(item).read()
            if len(data) != item.size:
                raise ValueError("member size mismatch")
            with dst.open("xb") as fp:
                fp.write(data)
            entries.append({"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    Path(report).write_text(json.dumps({"profile":"public-6f", "source_revision":source, "included_bytes":total, "files":sorted(entries,key=lambda x:x["path"])}, ensure_ascii=False), encoding="utf-8")

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--archive", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--report", required=True)
    a.add_argument("--source", required=True)
    args = a.parse_args()
    restore(args.archive, args.out, args.report, args.source)
