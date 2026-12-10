#!/usr/bin/env python3
"""Read-only publish-status record for one dataset folder. Stdlib only.

Uploads nothing, uses no token, no network, and never regenerates or edits
the source: it hashes README.md and data/ as-is and writes a JSON status
record to --out (which must be outside the source folder). The record
always starts NOT PUBLISHED with fetched_live_url null; a live URL can only
be set by record_fetch() from an HTTP status observed elsewhere, and only
for 2xx. Publishing is done only by the host "Publish a small open dataset"
play under this account's own name.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

OWNER = "hivepunk-864-6951a40d"
DEFAULT_NAME = "herdr-5799-dataset"
CSV_REL = "data/herdr_5799_repro_checklist.csv"
COLUMNS = ["issue_number", "repro_id", "category", "checklist_item", "status"]
EXPECTED_ROWS = 15
NOT_PUBLISHED = "NOT PUBLISHED (no live URL fetched)"
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(root):
    failures = []
    readme = root / "README.md"
    if not readme.is_file() or readme.stat().st_size == 0:
        failures.append("README.md missing or empty")
    csv_path = root / CSV_REL
    columns = None
    rows = None
    if not csv_path.is_file():
        failures.append("missing " + CSV_REL)
    else:
        try:
            with open(csv_path, newline="", encoding="utf-8") as f:
                r = csv.DictReader(f)
                columns = r.fieldnames
                rows = len(list(r))
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            failures.append("CSV unreadable: %s" % exc)
    if columns != COLUMNS:
        failures.append("columns mismatch: %s" % (",".join(columns) if columns else "none"))
    if rows != EXPECTED_ROWS:
        failures.append("row count %s expected %s" % (rows, EXPECTED_ROWS))
    return failures


def build_status(root, name=DEFAULT_NAME):
    root = Path(root)
    failures = verify(root)
    files = []
    if (root / "data").is_dir():
        candidates = [root / "README.md"] + sorted(
            q for q in (root / "data").rglob("*") if q.is_file())
    else:
        candidates = [root / "README.md"]
    for p in candidates:
        if p.is_file():
            entry = {"path": p.relative_to(root).as_posix(),
                     "bytes": p.stat().st_size, "sha256": sha256_file(p)}
            if p.suffix.lower() == ".csv":
                try:
                    with open(p, newline="", encoding="utf-8") as f:
                        entry["csv_data_rows"] = len(list(csv.DictReader(f)))
                except (OSError, UnicodeDecodeError, csv.Error):
                    entry["csv_data_rows"] = None
            files.append(entry)
    return {
        "repo_id": "%s/%s" % (OWNER, name),
        "expected_url": "https://huggingface.co/datasets/%s/%s" % (OWNER, name),
        "fetched_live_url": None,
        "http_status": None,
        "publish_status": NOT_PUBLISHED,
        "publish_as_is": True,
        "do_not_regenerate": [CSV_REL, "README.md"],
        "required_csv_columns": COLUMNS,
        "expected_csv_data_rows": EXPECTED_ROWS,
        "files": files,
        "verification_failures": failures,
        "verification_ok": not failures,
        "note": "uploaded by no one here; publish only via the host play under %s" % OWNER,
    }


def record_fetch(status, http_status):
    """Apply an externally observed HTTP status. Only 2xx sets a live URL."""
    status = dict(status)
    status["http_status"] = http_status
    if isinstance(http_status, int) and 200 <= http_status < 300:
        status["fetched_live_url"] = status["expected_url"]
        status["publish_status"] = "FETCHED %d (live URL recorded for this status)" % http_status
    else:
        status["fetched_live_url"] = None
        status["publish_status"] = NOT_PUBLISHED
    return status


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Read-only publish-status record (starts NOT PUBLISHED).")
    ap.add_argument("folder")
    ap.add_argument("--name", default=DEFAULT_NAME)
    ap.add_argument("--out", required=True, help="JSON path outside the source folder")
    a = ap.parse_args(argv)
    root = Path(a.folder)
    if not root.is_dir():
        print("FAIL not a directory: %s" % root)
        return 2
    if not NAME_RE.match(a.name):
        print("FAIL bad dataset name: %r" % a.name)
        return 2
    out = Path(a.out).resolve()
    root_r = root.resolve()
    if out == root_r or root_r in out.parents:
        print("FAIL --out must be outside the source folder")
        return 2
    st = build_status(root, a.name)
    if st["verification_failures"]:
        for f in st["verification_failures"]:
            print("FAIL " + f)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(st, indent=2) + "\n", encoding="utf-8")
    print("PASS status written: %s" % out)
    print("repo_id=%s publish_status=%s" % (st["repo_id"], st["publish_status"]))
    print("expected_url=%s (not fetched, not claimed)" % st["expected_url"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
