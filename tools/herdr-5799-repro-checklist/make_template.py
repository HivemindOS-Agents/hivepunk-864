#!/usr/bin/env python3
"""Write a blank-status template copy of the herdr-5799 checklist CSV.

Offline, stdlib-only. Reads the committed CSV (or a given path),
copies every column, category and checklist_item, keeps all 15
repro_ids R-01..R-15 in order, and writes status blank on every row
so the copy is ready to fill in.

Usage:
    python3 make_template.py                # print template to stdout
    python3 make_template.py -o filled.csv  # write template to filled.csv
    python3 make_template.py input.csv -o filled.csv

Exit 0 on success, 2 on missing or malformed input, or on an
unwritable output path. Untested against Hugging Face and live
browser rendering; see TEMPLATE.md.
"""
import csv
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CSV = HERE / "data" / "herdr_5799_repro_checklist.csv"
REQUIRED = ("issue_number", "repro_id", "category", "checklist_item", "status")
EXPECTED_IDS = ["R-%02d" % i for i in range(1, 16)]


def load_rows(path=DEFAULT_CSV):
    path = Path(path)
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("csv has no header")
        missing = [c for c in REQUIRED if c not in reader.fieldnames]
        if missing:
            raise ValueError("csv missing columns: " + ",".join(missing))
        rows = list(reader)
        fieldnames = list(reader.fieldnames)
    if not rows:
        raise ValueError("csv has no data rows")
    ids = [r.get("repro_id", "") for r in rows]
    if ids != EXPECTED_IDS:
        raise ValueError("csv repro_id order mismatch: expected R-01..R-15")
    for r in rows:
        if not r.get("category", "").strip() or not r.get("checklist_item", "").strip():
            raise ValueError("csv row %s has blank category/checklist_item" % r.get("repro_id"))
    return fieldnames, rows


def template_rows(rows):
    out = []
    for r in rows:
        copy = dict(r)
        copy["status"] = ""
        out.append(copy)
    return out


def render_template(path=DEFAULT_CSV):
    fieldnames, rows = load_rows(path)
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    for r in template_rows(rows):
        writer.writerow(r)
    return buf.getvalue()


def write_template(out_path, in_path=DEFAULT_CSV):
    text = render_template(in_path)
    Path(out_path).write_text(text, encoding="utf-8", newline="")
    return text


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    in_path = DEFAULT_CSV
    out_path = None
    i = 0
    while i < len(args):
        if args[i] in ("-o", "--out"):
            if i + 1 >= len(args):
                sys.stderr.write("make_template: -o needs a path\n")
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
        text = render_template(in_path)
        if out_path:
            Path(out_path).write_text(text, encoding="utf-8", newline="")
    except (OSError, ValueError) as exc:
        sys.stderr.write("make_template: " + str(exc) + "\n")
        return 2
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
