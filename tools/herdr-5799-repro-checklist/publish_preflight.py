#!/usr/bin/env python3
"""JSON preflight manifest for the herdr-5799-repro-checklist publish.

Offline, stdlib-only. Checks the two payload files (CSV, README),
requiring STRICT YAML front matter at the top of README.md with
non-empty pretty_name and license, and a 15-row R-01..R-15 CSV.
Prints a JSON manifest; exits 0 when ready, 1 when not. Uploads
nothing, no network.

Usage:
    python3 publish_preflight.py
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
DATASET_URL = "https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-repro-checklist"
REQUIRED_FRONT = ("pretty_name", "license")
EXPECTED_IDS = ["R-%02d" % i for i in range(1, 16)]


def parse_front_matter(text):
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return None, "README.md missing YAML front matter (must start with ---)"
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "README.md missing YAML front matter (must start with ---)"
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None, "README.md front matter is not closed"
    data = {}
    for line in lines[1:end]:
        if not line.strip() or line.strip().startswith("#"):
            continue
        if ":" not in line:
            return None, "README.md front matter malformed line: " + line
        key, _, val = line.partition(":")
        data[key.strip()] = val.strip().strip('"').strip("'")
    return data, None


def file_entry(rel):
    p = HERE / rel
    data = p.read_bytes()
    return {"path": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def manifest():
    errors = []
    files = []
    for rel in (CSV_REL, README_REL):
        try:
            files.append(file_entry(rel))
        except OSError as exc:
            errors.append("missing file %s: %s" % (rel, exc))
    csv_rows = 0
    csv_path = HERE / CSV_REL
    if csv_path.is_file():
        try:
            with open(csv_path, encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            csv_rows = len(rows)
            if csv_rows != 15:
                errors.append("csv_rows != 15: %d" % csv_rows)
            ids = [r.get("repro_id", "") for r in rows]
            if ids != EXPECTED_IDS:
                errors.append("csv repro_id order mismatch: expected R-01..R-15")
        except Exception as exc:
            errors.append("csv unreadable: %s" % exc)
    front_matter_ok = False
    readme_path = HERE / README_REL
    if readme_path.is_file():
        text = readme_path.read_text(encoding="utf-8")
        data, err = parse_front_matter(text)
        if err:
            errors.append(err)
        else:
            missing = [k for k in REQUIRED_FRONT if not data.get(k)]
            if missing:
                errors.append("front matter missing/empty: " + ",".join(missing))
            else:
                front_matter_ok = True
    else:
        errors.append("README.md missing")
    ready = (not errors) and front_matter_ok and csv_rows == 15 and len(files) == 2
    return {
        "ready": ready,
        "dataset_id": DATASET_ID,
        "dataset_url": DATASET_URL,
        "files": files,
        "csv_rows": csv_rows,
        "front_matter_ok": front_matter_ok,
        "errors": errors,
    }


def main(argv=None):
    man = manifest()
    sys.stdout.write(json.dumps(man, indent=2) + "\n")
    return 0 if man["ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
