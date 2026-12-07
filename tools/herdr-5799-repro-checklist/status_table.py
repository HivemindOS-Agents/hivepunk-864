#!/usr/bin/env python3
"""Markdown status table by category for a checklist CSV.

Offline, stdlib-only. Reads a CSV with at least the five core
columns (issue_number, repro_id, category, checklist_item, status),
classifies each row with the same rules as validate_filled.py
(done/n/a complete, missing/blank still missing, anything else
unknown), groups counts by category, and prints a Markdown table
with a TOTAL row. Exits 0 on a readable CSV, 2 on missing/malformed
input or an unwritable output path. No network.

Usage:
    python3 status_table.py                # committed CSV
    python3 status_table.py filled.csv     # filled.csv
    python3 status_table.py filled.csv -o table.md
"""
import csv
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CSV = HERE / "data" / "herdr_5799_repro_checklist.csv"
REQUIRED = ("issue_number", "repro_id", "category", "checklist_item", "status")
COMPLETE = {"done", "n/a"}
MISSING = {"missing", ""}


def table_from_text(text):
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None:
        raise ValueError("csv has no header")
    missing_cols = [c for c in REQUIRED if c not in reader.fieldnames]
    if missing_cols:
        raise ValueError("csv missing columns: " + ",".join(missing_cols))
    rows = list(reader)
    by_category = {}
    for r in rows:
        rid = (r.get("repro_id") or "").strip()
        status = (r.get("status") or "").strip().lower()
        cat = (r.get("category") or "").strip() or "(uncategorised)"
        bucket = by_category.setdefault(
            cat,
            {"category": cat, "total": 0, "complete": 0, "still_missing": 0,
             "unknown": 0, "outstanding": []},
        )
        bucket["total"] += 1
        if status in COMPLETE:
            bucket["complete"] += 1
        elif status in MISSING:
            bucket["still_missing"] += 1
            bucket["outstanding"].append(rid)
        else:
            bucket["unknown"] += 1
            bucket["outstanding"].append(rid)
    categories = [by_category[c] for c in sorted(by_category)]
    total = {
        "category": "TOTAL",
        "total": sum(b["total"] for b in categories),
        "complete": sum(b["complete"] for b in categories),
        "still_missing": sum(b["still_missing"] for b in categories),
        "unknown": sum(b["unknown"] for b in categories),
        "outstanding": [rid for b in categories for rid in b["outstanding"]],
    }
    return {"total_rows": len(rows), "by_category": categories, "total": total}


def render_table(rep):
    lines = []
    lines.append("# herdr #5799 repro checklist — status by category")
    lines.append("")
    lines.append("| Category | Total | Complete | Still missing | Unknown | Outstanding ids |")
    lines.append("| --- | ---: | ---: | ---: | ---: | --- |")
    for b in rep["by_category"] + [rep["total"]]:
        outstanding = ", ".join(b["outstanding"]) if b["outstanding"] else "—"
        lines.append(
            "| %s | %d | %d | %d | %d | %s |"
            % (b["category"], b["total"], b["complete"], b["still_missing"], b["unknown"], outstanding)
        )
    lines.append("")
    return "\n".join(lines)


def build_table(path):
    text = Path(path).read_text(encoding="utf-8")
    return render_table(table_from_text(text))


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    in_path = DEFAULT_CSV
    out_path = None
    i = 0
    while i < len(args):
        if args[i] in ("-o", "--out"):
            if i + 1 >= len(args):
                sys.stderr.write("status_table: -o needs a path\n")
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
        text = build_table(in_path)
        if out_path:
            Path(out_path).write_text(text, encoding="utf-8", newline="")
    except (OSError, ValueError) as exc:
        sys.stderr.write("status_table: " + str(exc) + "\n")
        return 2
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
