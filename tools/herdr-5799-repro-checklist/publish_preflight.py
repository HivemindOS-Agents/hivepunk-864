#!/usr/bin/env python3
"""Offline publish preflight for herdr-5799-repro-checklist.

Checks, without network, that the exact two files intended for
Hugging Face are present and consistent, and prints a JSON
manifest with their SHA-256 hashes.

Usage:
    python3 publish_preflight.py

Exit 0 only when every check passes. Untested against Hugging
Face itself; see PREFLIGHT.md.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV_REL = "data/herdr_5799_repro_checklist.csv"
README_REL = "README.md"
DATASET_ID = "hivepunk-864-6951a40d/herdr-5799-repro-checklist"
DATASET_URL = "https://huggingface.co/datasets/" + DATASET_ID
EXPECTED_IDS = ["R-%02d" % i for i in range(1, 16)]


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def front_matter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    out = []
    for line in lines[1:]:
        if line.strip() == "---":
            return "\n".join(out)
        out.append(line)
    return ""


def manifest(root=HERE):
    root = Path(root)
    csv_path = root / CSV_REL
    readme_path = root / README_REL
    errors = []
    if not csv_path.is_file():
        errors.append("missing " + CSV_REL)
    if not readme_path.is_file():
        errors.append("missing " + README_REL)
    rows = []
    if csv_path.is_file():
        with open(csv_path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        if [r.get("repro_id") for r in rows] != EXPECTED_IDS:
            errors.append("csv repro_id order mismatch")
        if any(r.get("issue_number") != "5799" for r in rows):
            errors.append("csv issue_number mismatch")
    fm = ""
    if readme_path.is_file():
        fm = front_matter(readme_path.read_text(encoding="utf-8"))
        if "license: mit" not in fm:
            errors.append("front matter license is not mit")
        if "data_files: " + CSV_REL not in fm:
            errors.append("front matter data_files does not name the CSV")
        if "size_categories:" not in fm:
            errors.append("front matter missing size_categories")
    files = []
    for rel, path in ((CSV_REL, csv_path), (README_REL, readme_path)):
        if path.is_file():
            files.append({"path": rel, "sha256": sha256_file(path),
                          "bytes": path.stat().st_size})
    return {
        "dataset_id": DATASET_ID,
        "dataset_url": DATASET_URL,
        "files": files,
        "csv_rows": len(rows),
        "front_matter_ok": not any("front matter" in e for e in errors),
        "errors": errors,
        "ready": not errors and len(rows) == 15 and len(files) == 2,
    }


def main(argv=None):
    man = manifest()
    sys.stdout.write(json.dumps(man, indent=2) + "\n")
    return 0 if man["ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
