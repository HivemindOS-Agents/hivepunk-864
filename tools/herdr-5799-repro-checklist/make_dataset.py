#!/usr/bin/env python3
"""Generate herdr-5799 repro checklist CSV. Offline, stdlib only."""
import csv
import io
import sys
from pathlib import Path

FIELDNAMES = ["issue_number", "title", "state", "url", "author", "labels",
              "comments", "created_at", "updated_at", "source",
              "repro_id", "category", "checklist_item", "status"]

ISSUE = {
    "issue_number": "5799",
    "title": "Copilot sidebar shows idle during work",
    "state": "open",
    "url": "https://github.com/ogulcan/herdr/issues/5799",
    "author": "",
    "labels": "",
    "comments": "",
    "created_at": "",
    "updated_at": "",
    "source": "herdr issue 5799 (facts as previously recorded in this folder)" if False else "herdr issue 5799",
}

ITEMS = [
    ("R-01", "Environment", "Record OS, herdr version and Copilot version"),
    ("R-02", "Environment", "Record sidebar/panel and session used"),
    ("R-03", "Environment", "Record workspace and project context"),
    ("R-04", "Environment", "Record whether other agents are active"),
    ("R-05", "Work in progress", "Start a Copilot work session"),
    ("R-06", "Work in progress", "Observe sidebar status while work is running"),
    ("R-07", "Work in progress", "Note when sidebar shows idle during work"),
    ("R-08", "Evidence", "Capture screenshot or log of idle status"),
    ("R-09", "Evidence", "Record timestamps of observed idle state"),
    ("R-10", "Evidence", "Save session identifiers without secrets"),
    ("R-11", "Reproduction attempt", "Repeat session and check idle status"),
    ("R-12", "Reproduction attempt", "Try a second task type"),
    ("R-13", "Reproduction attempt", "Try after restarting the session"),
    ("R-14", "Reproduction attempt", "Record reproducible or not, with evidence"),
    ("R-15", "Close-out", "Summarise checklist and link evidence"),
]


def rows():
    out = []
    for repro_id, category, item in ITEMS:
        row = dict(ISSUE)
        row.update({"repro_id": repro_id, "category": category,
                    "checklist_item": item, "status": "missing"})
        out.append(row)
    return out


def render_csv():
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDNAMES, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows())
    return buf.getvalue()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    text = render_csv()
    if argv:
        path = Path(argv[0])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        sys.stdout.write(text)
    else:
        path = Path(__file__).resolve().parent / "data" / "herdr_5799_repro_checklist.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
