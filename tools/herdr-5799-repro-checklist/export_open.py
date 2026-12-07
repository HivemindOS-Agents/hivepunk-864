#!/usr/bin/env python3
"""Export outstanding checklist items from a CSV.

Offline, stdlib-only. Reads a CSV with at least the five core
columns (issue_number, repro_id, category, checklist_item, status)
and classifies each row with the same rules as validate_filled.py,
progress_report.py and status_table.py:

  done/n/a        complete (not exported)
  missing/blank   still missing (exported as open)
  anything else   unknown (NOT silently exported as open; reported
                  on stderr by the CLI and by unknown_rows_from_text)

Exports the still-missing rows in one of three formats:

  ids   one repro_id per line (default)
  tsv   tab-separated repro_id, category, checklist_item, status
  list  Markdown task list: - [ ] R-01 (category) item

Exits 0 on a readable CSV, 2 on missing/malformed input or an
unwritable output path. No network.

Usage:
    python3 export_open.py
    python3 export_open.py filled.csv --format tsv
    python3 export_open.py filled.csv --format list -o open.md
"""
import csv
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CSV = HERE / "data" / "herdr_5799_repro_checklist.csv"
REQUIRED = ("issue_number", "repro_id", "category", "checklist_item", "status")
COMPLETE = {"done", "n/a"}
OPEN = {"missing", ""}
FORMATS = ("ids", "tsv", "list")


def _rows_from_text(text):
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None:
        raise ValueError("csv has no header")
    missing_cols = [c for c in REQUIRED if c not in reader.fieldnames]
    if missing_cols:
        raise ValueError("csv missing columns: " + ",".join(missing_cols))
    return list(reader)


def open_rows_from_text(text):
    return [
        r for r in _rows_from_text(text)
        if (r.get("status") or "").strip().lower() in OPEN
    ]


def unknown_rows_from_text(text):
    return [
        r for r in _rows_from_text(text)
        if (r.get("status") or "").strip().lower() not in COMPLETE
        and (r.get("status") or "").strip().lower() not in OPEN
    ]


def render_export(rows, fmt="ids"):
    if fmt not in FORMATS:
        raise ValueError("unknown format: " + str(fmt))
    if fmt == "ids":
        return "".join((r.get("repro_id") or "").strip() + "\n" for r in rows)
    if fmt == "tsv":
        lines = ["repro_id\tcategory\tchecklist_item\tstatus"]
        for r in rows:
            lines.append("\t".join([
                (r.get("repro_id") or "").strip(),
                (r.get("category") or "").strip(),
                (r.get("checklist_item") or "").strip(),
                (r.get("status") or "").strip(),
            ]))
        return "\n".join(lines) + "\n"
    lines = []
    for r in rows:
        lines.append("- [ ] %s (%s) %s" % (
            (r.get("repro_id") or "").strip(),
            (r.get("category") or "").strip(),
            (r.get("checklist_item") or "").strip(),
        ))
    return "\n".join(lines) + ("\n" if lines else "")


def build_export(path, fmt="ids"):
    text = Path(path).read_text(encoding="utf-8")
    return render_export(open_rows_from_text(text), fmt)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    in_path = DEFAULT_CSV
    out_path = None
    fmt = "ids"
    i = 0
    while i < len(args):
        if args[i] in ("-o", "--out"):
            if i + 1 >= len(args):
                sys.stderr.write("export_open: -o needs a path\n")
                return 2
            out_path = args[i + 1]
            i += 2
        elif args[i] == "--format":
            if i + 1 >= len(args):
                sys.stderr.write("export_open: --format needs ids, tsv or list\n")
                return 2
            fmt = args[i + 1]
            i += 2
        elif args[i] in ("-h", "--help"):
            sys.stdout.write(__doc__)
            return 0
        else:
            in_path = Path(args[i])
            i += 1
    if fmt not in FORMATS:
        sys.stderr.write("export_open: unknown format: " + fmt + "\n")
        return 2
    try:
        raw = Path(in_path).read_text(encoding="utf-8")
        unknown = unknown_rows_from_text(raw)
        text = render_export(open_rows_from_text(raw), fmt)
        if out_path:
            Path(out_path).write_text(text, encoding="utf-8", newline="")
    except (OSError, ValueError) as exc:
        sys.stderr.write("export_open: " + str(exc) + "\n")
        return 2
    if unknown:
        flagged = ", ".join(
            "%s=%s" % ((r.get("repro_id") or "").strip(), (r.get("status") or "").strip())
            for r in unknown
        )
        sys.stderr.write(
            "export_open: %d unknown status row(s) not exported as open: %s\n"
            % (len(unknown), flagged)
        )
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
