#!/usr/bin/env python3
"""Compare two herdr #5799 checklist CSVs by repro_id.

Offline, stdlib-only. Reads a base CSV and a filled/other CSV
with the five core columns (issue_number, repro_id, category,
checklist_item, status), matches rows by repro_id, and reports:
changed rows (status differs), newly complete rows (now done/n/a),
newly open rows (now missing/blank), ids present in base but
missing from other, and unknown statuses in other. Unknown
statuses are flagged and are never counted as complete or open.
Blank status is normalized to 'missing'.

Usage:
    python3 diff_checklist.py filled.csv
    python3 diff_checklist.py base.csv filled.csv
    python3 diff_checklist.py base.csv filled.csv --json -o diff.json

With one argument, that file is compared against the committed
CSV; with none, the committed CSV is compared with itself.
Exits 0 when both readable CSVs were processed, 2 on missing or
malformed input or an unwritable output path. No network.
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
    rows = {}
    for row in reader:
        rid = (row.get("repro_id") or "").strip()
        if rid:
            rows[rid] = row
    return rows


def _status(row):
    return (row.get("status") or "").strip().lower() or "missing"


def _raw_status(row):
    return (row.get("status") or "").strip().lower()


def diff_from_texts(base_text, other_text):
    base = _rows_from_text(base_text)
    other = _rows_from_text(other_text)
    base_ids = list(base)
    other_ids = list(other)
    changed = []
    newly_complete = []
    newly_open = []
    for rid in base_ids:
        if rid not in other:
            continue
        frm = _status(base[rid])
        to = _status(other[rid])
        if frm != to:
            changed.append({"repro_id": rid, "category": (other[rid].get("category") or "").strip(), "from": frm, "to": to})
            if to in COMPLETE:
                newly_complete.append(rid)
            elif _raw_status(other[rid]) in OPEN or to == "missing":
                newly_open.append(rid)
    unknown = [
        {"repro_id": rid, "status": (other[rid].get("status") or "").strip()}
        for rid in other_ids
        if _raw_status(other[rid]) not in COMPLETE and _raw_status(other[rid]) not in OPEN
    ]
    return {
        "base_rows": len(base),
        "other_rows": len(other),
        "changed_count": len(changed),
        "changed": changed,
        "newly_complete": newly_complete,
        "newly_open": newly_open,
        "missing_in_other": [r for r in base_ids if r not in other],
        "extra_in_other": [r for r in other_ids if r not in base],
        "unknown": unknown,
        "unknown_count": len(unknown),
    }


def render_diff(report, as_json=False):
    if as_json:
        return json.dumps(report, indent=2) + "\n"
    lines = []
    lines.append("# herdr #5799 repro checklist — diff")
    lines.append("")
    lines.append("Base rows: %d" % report["base_rows"])
    lines.append("Other rows: %d" % report["other_rows"])
    lines.append("Changed: %d" % report["changed_count"])
    lines.append("Newly complete: %d" % len(report["newly_complete"]))
    lines.append("Newly open: %d" % len(report["newly_open"]))
    lines.append("Unknown in other: %d" % report["unknown_count"])
    lines.append("")
    lines.append("## Changed")
    lines.append("")
    if report["changed"]:
        for c in report["changed"]:
            lines.append("- %s (%s): %s -> %s" % (c["repro_id"], c["category"], c["from"], c["to"]))
    else:
        lines.append("None.")
    if report["missing_in_other"]:
        lines.append("")
        lines.append("## Missing in other")
        lines.append("")
        for rid in report["missing_in_other"]:
            lines.append("- %s" % rid)
    if report["unknown"]:
        lines.append("")
        lines.append("## Unknown statuses in other")
        lines.append("")
        for u in report["unknown"]:
            lines.append("- %s: %s" % (u["repro_id"], u["status"]))
    return "\n".join(lines) + "\n"


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    out_path = None
    as_json = False
    paths = []
    i = 0
    while i < len(args):
        if args[i] in ("-o", "--out"):
            if i + 1 >= len(args):
                sys.stderr.write("diff_checklist: -o needs a path\n")
                return 2
            out_path = args[i + 1]
            i += 2
        elif args[i] == "--json":
            as_json = True
            i += 1
        elif args[i] in ("-h", "--help"):
            sys.stdout.write(__doc__)
            return 0
        else:
            paths.append(Path(args[i]))
            i += 1
    if len(paths) > 2:
        sys.stderr.write("diff_checklist: at most two csv paths\n")
        return 2
    try:
        if len(paths) == 2:
            base_text = paths[0].read_text(encoding="utf-8")
            other_text = paths[1].read_text(encoding="utf-8")
        elif len(paths) == 1:
            base_text = DEFAULT_CSV.read_text(encoding="utf-8")
            other_text = paths[0].read_text(encoding="utf-8")
        else:
            base_text = DEFAULT_CSV.read_text(encoding="utf-8")
            other_text = base_text
        report = diff_from_texts(base_text, other_text)
        text = render_diff(report, as_json)
        if out_path:
            Path(out_path).write_text(text, encoding="utf-8", newline="")
    except (OSError, ValueError) as exc:
        sys.stderr.write("diff_checklist: " + str(exc) + "\n")
        return 2
    if report["unknown"]:
        flagged = ", ".join("%s=%s" % (u["repro_id"], u["status"]) for u in report["unknown"])
        sys.stderr.write("diff_checklist: %d unknown status row(s) in other: %s\n" % (report["unknown_count"], flagged))
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
