#!/usr/bin/env python3
"""Validate a filled-in copy of the herdr-5799 checklist CSV offline.

Reads a CSV with at least the five core columns (issue_number,
repro_id, category, checklist_item, status) and prints a JSON
report. Statuses done and n/a count as complete; missing or blank
counts as still missing; any other status is unknown. repro_ids
must be exactly R-01..R-15 with none absent or duplicated.

Exit 0 only when every item is done or n/a; 1 when items are
still missing or unknown (including bad ids); 2 on missing or
malformed CSV. Stdlib only, no network.

Usage:
    python3 validate_filled.py [csv_path]
"""
import csv
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CSV = HERE / "data" / "herdr_5799_repro_checklist.csv"
REQUIRED = ("issue_number", "repro_id", "category", "checklist_item", "status")
EXPECTED_IDS = ["R-%02d" % i for i in range(1, 16)]
COMPLETE = {"done", "n/a"}
MISSING = {"missing", ""}
KNOWN = COMPLETE | MISSING


def validate_text(text):
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None:
        raise ValueError("csv has no header")
    missing_cols = [c for c in REQUIRED if c not in reader.fieldnames]
    if missing_cols:
        raise ValueError("csv missing columns: " + ",".join(missing_cols))
    rows = list(reader)
    still_missing = []
    unknown_status = []
    ids_seen = []
    for r in rows:
        rid = (r.get("repro_id") or "").strip()
        status = (r.get("status") or "").strip().lower()
        ids_seen.append(rid)
        if status in MISSING:
            still_missing.append(rid)
        elif status not in COMPLETE:
            unknown_status.append({"repro_id": rid, "status": status})
    bad_ids = sorted(set(i for i in ids_seen if i not in EXPECTED_IDS))
    absent_ids = [i for i in EXPECTED_IDS if i not in ids_seen]
    duplicate_ids = sorted(set(i for i in ids_seen if ids_seen.count(i) > 1))
    ok = not still_missing and not unknown_status and not bad_ids and not absent_ids and not duplicate_ids
    return {
        "total_rows": len(rows),
        "ok": ok,
        "still_missing": still_missing,
        "still_missing_count": len(still_missing),
        "unknown_status": unknown_status,
        "bad_ids": bad_ids,
        "absent_ids": absent_ids,
        "duplicate_ids": duplicate_ids,
        "complete_count": len(rows) - len(still_missing) - len(unknown_status),
    }


def validate_file(path):
    text = Path(path).read_text(encoding="utf-8")
    report = validate_text(text)
    report["csv"] = str(path)
    return report


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    path = Path(args[0]) if args else DEFAULT_CSV
    try:
        report = validate_file(path)
    except (OSError, ValueError) as exc:
        sys.stderr.write("validate_filled: " + str(exc) + "\n")
        return 2
    sys.stdout.write(json.dumps(report, indent=2) + "\n")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
