#!/usr/bin/env python3
"""Print the next still-missing checklist item.

Offline, stdlib-only. Reads a CSV with the five core columns
(issue_number, repro_id, category, checklist_item, status) and
returns the first row, in file order, whose status is missing or
blank. Rows marked done/n/a are complete. Rows with any other
status are unknown: they are never returned as next and are
flagged on stderr by the CLI.

Usage:
    python3 next_item.py
    python3 next_item.py filled.csv
    python3 next_item.py filled.csv --category Environment
    python3 next_item.py filled.csv --json
    python3 next_item.py filled.csv -o next.txt

Exits 0 when a readable CSV was processed (even if none is open),
2 on missing/malformed input, an unknown category spelling that
matches no row, or an unwritable output path. No network.
"""
import csv
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CSV = HERE / "data" / "herdr_5799_repro_checklist.csv"
REQUIRED = ("issue_number", "repro_id", "category", "checklist_item", "status")
COMPLETE = {"done", "n/a"}
OPEN = {"missing", ""}


def _rows_from_text(text):
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None:
        raise ValueError("csv has no header")
    missing_cols = [c for c in REQUIRED if c not in reader.fieldnames]
    if missing_cols:
        raise ValueError("csv missing columns: " + ",".join(missing_cols))
    return list(reader)


def _status(row):
    return (row.get("status") or "").strip().lower()


def _canonical_status(row):
    # Original check: a blank template status is 'missing', not ''.
    # Normalize so text and JSON output agree with the other tools,
    # which count blank as still-missing and report it as missing.
    return _status(row) or "missing"


def unknown_rows_from_text(text):
    return [
        r for r in _rows_from_text(text)
        if _status(r) not in COMPLETE and _status(r) not in OPEN
    ]


def next_item_from_text(text, category=None):
    rows = _rows_from_text(text)
    if category is not None:
        wanted = category.strip().lower()
        rows = [r for r in rows if (r.get("category") or "").strip().lower() == wanted]
        if not rows:
            raise ValueError("no rows in category: " + category)
    for row in rows:
        if _status(row) in OPEN:
            return {
                "issue_number": (row.get("issue_number") or "").strip(),
                "repro_id": (row.get("repro_id") or "").strip(),
                "category": (row.get("category") or "").strip(),
                "checklist_item": (row.get("checklist_item") or "").strip(),
                "status": _canonical_status(row),
            }
    return None


def render_next(item, as_json=False):
    if item is None:
        return ""
    if as_json:
        return json.dumps(item, indent=2) + "\n"
    return "%s (%s) %s [%s]\n" % (
        item["repro_id"], item["category"], item["checklist_item"], item["status"] or "missing"
    )


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    in_path = DEFAULT_CSV
    out_path = None
    category = None
    as_json = False
    i = 0
    while i < len(args):
        if args[i] in ("-o", "--out"):
            if i + 1 >= len(args):
                sys.stderr.write("next_item: -o needs a path\n")
                return 2
            out_path = args[i + 1]
            i += 2
        elif args[i] == "--category":
            if i + 1 >= len(args):
                sys.stderr.write("next_item: --category needs a name\n")
                return 2
            category = args[i + 1]
            i += 2
        elif args[i] == "--json":
            as_json = True
            i += 1
        elif args[i] in ("-h", "--help"):
            sys.stdout.write(__doc__)
            return 0
        else:
            in_path = Path(args[i])
            i += 1
    try:
        raw = Path(in_path).read_text(encoding="utf-8")
        unknown = unknown_rows_from_text(raw)
        text = render_next(next_item_from_text(raw, category), as_json)
        if out_path:
            Path(out_path).write_text(text, encoding="utf-8", newline="")
    except (OSError, ValueError) as exc:
        sys.stderr.write("next_item: " + str(exc) + "\n")
        return 2
    if unknown:
        flagged = ", ".join(
            "%s=%s" % ((r.get("repro_id") or "").strip(), (r.get("status") or "").strip())
            for r in unknown
        )
        sys.stderr.write(
            "next_item: %d unknown status row(s) skipped: %s\n" % (len(unknown), flagged)
        )
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
