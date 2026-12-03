#!/usr/bin/env python3
"""Generate herdr issue 5799 repro-checklist dataset (offline, stdlib only).
Writes data/herdr_5799_repro_checklist.csv when run as a script, or
returns CSV text via rows_to_csv(build_rows()).
"""
import csv
import io
import sys
from pathlib import Path

FIELDNAMES = ["issue_number", "title", "state", "url", "author", "labels", "comments", "created_at", "updated_at", "source", "repro_id", "category", "checklist_item", "status"]

ISSUE = {
    "issue_number": "5799",
    "title": "Copilot sidebar shows idle during work",
    "state": "open",
    "url": "https://github.com/herdrdev/herdr/issues/5799",
    "author": "KevInTheCloud5617",
    "labels": "bug;windows;p2;agent-detection;triaged",
    "comments": "9",
    "created_at": "2026-11-04T13:31:12Z",
    "updated_at": "2026-11-30T20:14:49Z",
    "source": "https://github.com/herdrdev/herdr/issues/5799",
}

CHECKLIST = [
    ("R-01", "Environment", "herdr version and build and install source"),
    ("R-02", "Environment", "OS and shell and terminal name and version"),
    ("R-03", "Environment", "Copilot model and mode and auth type without tokens"),
    ("R-04", "Environment", "Config files in use sanitized paths only no secrets"),
    ("R-05", "Work in progress", "Actual task or prompt given to Copilot verbatim"),
    ("R-06", "Work in progress", "Start time with timezone and when idle first observed"),
    ("R-07", "Work in progress", "Output or file changes expected during that window"),
    ("R-08", "Evidence", "Logs relevant excerpt with timestamps sanitized"),
    ("R-09", "Evidence", "How idle was determined status label or UI or process state"),
    ("R-10", "Evidence", "Screenshot or recording or note that none exists"),
    ("R-11", "Reproduction attempt", "Exact steps to reproduce in order from clean state"),
    ("R-12", "Reproduction attempt", "Expected behaviour versus observed behaviour separately"),
    ("R-13", "Reproduction attempt", "Frequency always or sometimes or once and follow-up runs"),
    ("R-14", "Reproduction attempt", "Whether second machine or user or session shows same"),
    ("R-15", "Close-out", "What rules out benign explanation or not checked"),
]


def build_rows():
    rows = []
    for repro_id, category, item in CHECKLIST:
        row = dict(ISSUE)
        row.update({"repro_id": repro_id, "category": category, "checklist_item": item, "status": "missing"})
        rows.append(row)
    return rows


def rows_to_csv(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDNAMES, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def write_csv(path):
    text = rows_to_csv(build_rows())
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")
    return text


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    out = argv[0] if argv else str(Path(__file__).resolve().parent / "data" / "herdr_5799_repro_checklist.csv")
    text = write_csv(out)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
