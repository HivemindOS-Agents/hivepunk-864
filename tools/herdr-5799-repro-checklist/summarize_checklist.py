#!/usr/bin/env python3
"""Offline summary for herdr-5799-repro-checklist CSV.

Reads data/herdr_5799_repro_checklist.csv (or a given path), counts
rows by category and status, and prints JSON. No network.

Usage:
    python3 summarize_checklist.py [csv_path]

Exit 0 on success, 2 on missing/bad input. Untested against
Hugging Face; see SUMMARIZE.md.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CSV = HERE / "data" / "herdr_5799_repro_checklist.csv"
REQUIRED = ("issue_number", "repro_id", "category", "checklist_item", "status")


def summarize(path=DEFAULT_CSV):
    path = Path(path)
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("csv has no header")
        missing = [c for c in REQUIRED if c not in reader.fieldnames]
        if missing:
            raise ValueError("csv missing columns: " + ",".join(missing))
        rows = list(reader)
    issues = Counter(r["issue_number"] for r in rows)
    categories = Counter(r["category"] for r in rows)
    statuses = Counter(r["status"] for r in rows)
    ids = [r["repro_id"] for r in rows]
    return {
        "csv": str(path),
        "total_rows": len(rows),
        "ids": ids,
        "ids_in_order": ids == sorted(ids),
        "issues": dict(sorted(issues.items())),
        "by_category": dict(sorted(categories.items())),
        "by_status": dict(sorted(statuses.items())),
        "all_items_nonempty": all(bool(r["checklist_item"].strip()) for r in rows),
    }


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    path = Path(args[0]) if args else DEFAULT_CSV
    try:
        summary = summarize(path)
    except (OSError, ValueError) as exc:
        sys.stderr.write("summarize_checklist: " + str(exc) + "\n")
        return 2
    sys.stdout.write(json.dumps(summary, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
