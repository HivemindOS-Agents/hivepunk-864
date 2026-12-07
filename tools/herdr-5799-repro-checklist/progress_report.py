#!/usr/bin/env python3
"""Write a Markdown progress report for a filled-in checklist CSV.

Offline, stdlib-only. Reads a CSV with at least the five core
columns (issue_number, repro_id, category, checklist_item, status),
classifies each row with the same rules as validate_filled.py
(done/n/a complete, missing/blank still missing, anything else
unknown), and prints a Markdown report listing items still
outstanding. Exits 0 on a readable CSV, 2 on missing/malformed
input or an unwritable output path. No network.

Usage:
    python3 progress_report.py                # report for committed CSV
    python3 progress_report.py filled.csv     # report for filled.csv
    python3 progress_report.py filled.csv -o report.md
"""
import csv
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CSV = HERE / "data" / "herdr_5799_repro_checklist.csv"
REQUIRED = ("issue_number", "repro_id", "category", "checklist_item", "status")
EXPECTED_IDS = ["R-%02d" % i for i in range(1, 16)]
COMPLETE = {"done", "n/a"}
MISSING = {"missing", ""}


def report_from_text(text):
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None:
        raise ValueError("csv has no header")
    missing_cols = [c for c in REQUIRED if c not in reader.fieldnames]
    if missing_cols:
        raise ValueError("csv missing columns: " + ",".join(missing_cols))
    rows = list(reader)
    still_missing = []
    unknown = []
    complete = []
    ids = []
    for r in rows:
        rid = (r.get("repro_id") or "").strip()
        status = (r.get("status") or "").strip().lower()
        cat = (r.get("category") or "").strip()
        item = (r.get("checklist_item") or "").strip()
        ids.append(rid)
        if status in MISSING:
            still_missing.append({"repro_id": rid, "category": cat, "checklist_item": item})
        elif status in COMPLETE:
            complete.append(rid)
        else:
            unknown.append({"repro_id": rid, "status": status, "category": cat})
    bad = sorted(set(i for i in ids if i not in EXPECTED_IDS))
    absent = [i for i in EXPECTED_IDS if i not in ids]
    dup = sorted(set(i for i in ids if ids.count(i) > 1))
    return {
        "total_rows": len(rows),
        "complete": complete,
        "complete_count": len(complete),
        "still_missing": still_missing,
        "still_missing_count": len(still_missing),
        "unknown": unknown,
        "unknown_count": len(unknown),
        "bad_ids": bad,
        "absent_ids": absent,
        "duplicate_ids": dup,
    }


def render_report(rep):
    lines = []
    lines.append("# herdr #5799 repro checklist — progress")
    lines.append("")
    lines.append("Total rows: %d" % rep["total_rows"])
    lines.append("Complete (done/n/a): %d" % rep["complete_count"])
    lines.append("Still missing: %d" % rep["still_missing_count"])
    lines.append("Unknown status: %d" % rep["unknown_count"])
    lines.append("")
    if rep["bad_ids"]:
        lines.append("Bad ids: " + ",".join(rep["bad_ids"]))
    if rep["absent_ids"]:
        lines.append("Absent ids: " + ",".join(rep["absent_ids"]))
    if rep["duplicate_ids"]:
        lines.append("Duplicate ids: " + ",".join(rep["duplicate_ids"]))
    if rep["bad_ids"] or rep["absent_ids"] or rep["duplicate_ids"]:
        lines.append("")
    lines.append("## Still missing")
    lines.append("")
    if rep["still_missing"]:
        for e in rep["still_missing"]:
            lines.append("- [ ] %s (%s) %s" % (e["repro_id"], e["category"], e["checklist_item"]))
    else:
        lines.append("None.")
    lines.append("")
    lines.append("## Unknown status")
    lines.append("")
    if rep["unknown"]:
        for e in rep["unknown"]:
            lines.append("- %s: %s (%s)" % (e["repro_id"], e["status"], e["category"]))
    else:
        lines.append("None.")
    lines.append("")
    lines.append("## Complete")
    lines.append("")
    if rep["complete"]:
        for rid in rep["complete"]:
            lines.append("- [x] " + rid)
    else:
        lines.append("None.")
    lines.append("")
    return "\n".join(lines)


def build_report(path):
    text = Path(path).read_text(encoding="utf-8")
    return render_report(report_from_text(text))


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    in_path = DEFAULT_CSV
    out_path = None
    i = 0
    while i < len(args):
        if args[i] in ("-o", "--out"):
            if i + 1 >= len(args):
                sys.stderr.write("progress_report: -o needs a path\n")
                return 2
            out_path = args[i + 1]
            i += 2
        elif args[i] in ("-h", "--help"):
            sys.stdout.write(__doc__)
            return 0
        else:
            in_path = Path(args[i])
            i += 1
    try:
        text = build_report(in_path)
        if out_path:
            Path(out_path).write_text(text, encoding="utf-8", newline="")
    except (OSError, ValueError) as exc:
        sys.stderr.write("progress_report: " + str(exc) + "\n")
        return 2
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
