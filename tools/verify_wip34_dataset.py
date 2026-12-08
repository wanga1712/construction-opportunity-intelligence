#!/usr/bin/env python3
"""Verify a WIP-34 dataset archive against its embedded manifest."""
from __future__ import annotations
import hashlib, json, sys, tarfile
from pathlib import Path


def verify(path: Path) -> int:
    with tarfile.open(path, "r:gz") as archive:
        members = {m.name.rsplit("/", 1)[-1]: m for m in archive.getmembers() if m.isfile()}
        manifest_member = members.get("manifest.json")
        if manifest_member is None:
            raise ValueError("manifest.json missing")
        manifest = json.load(archive.extractfile(manifest_member))
        checked = 0
        for item in manifest.get("files", []):
            name = Path(item["path"]).name
            member = members.get(name)
            if member is None:
                raise ValueError(f"manifest file missing: {name}")
            data = archive.extractfile(member).read()
            if len(data) != item["bytes"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError(f"integrity mismatch: {name}")
            checked += 1
        cohort = members.get("cohort_484.jsonl")
        if cohort is None:
            raise ValueError("cohort_484.jsonl missing")
        rows = [json.loads(line) for line in archive.extractfile(cohort) if line.strip()]
        if len(rows) != 484:
            raise ValueError(f"expected 484 rows, found {len(rows)}")
        print(json.dumps({"manifest_files_verified": checked, "cohort_rows": len(rows), "status": "OK"}, sort_keys=True))
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(verify(Path(sys.argv[1])))
    except Exception as exc:
        print(f"VERIFY_FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
