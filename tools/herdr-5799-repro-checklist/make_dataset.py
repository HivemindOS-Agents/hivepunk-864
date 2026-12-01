#!/usr/bin/env python3
"""Generate a CSV dataset for herdr issue 5799 from embedded fetched facts.

One row per repro-checklist item (R-01..R-15), with issue-level fields
repeated on each row. Offline, standard library only; reads no files and
makes no network calls. The issue facts were fetched from the source URL
below via a paid x402 GitHub-issues search on 2026-12-01; the checklist
items mirror tools/herdr-5799-repro-checklist/repro_items.json as known at
build time, embedded here because this tool must run alone in its folder.
"""
import argparse
import csv
import io
import sys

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

# (repro_id, category, checklist_item, status) -- all missing per checklist.
REPRO_ITEMS = [
    ("R-01", "Environment", "herdr version and build and install source", "missing"),
    ("R-02", "Environment", "OS and shell and terminal name and version", "missing"),
    ("R-03", "Environment", "Copilot model and mode and auth type without tokens", "missing"),
    ("R-04", "Environment", "Config files in use sanitized paths only no secrets", "missing"),
    ("R-05", "Work in progress", "Actual task or prompt given to Copilot verbatim", "missing"),
    ("R-06", "Work in progress", "Start time with timezone and when idle first observed", "missing"),
    ("R-07", "Work in progress", "Output or file changes expected during that window", "missing"),
    ("R-08", "Evidence", "Logs relevant excerpt with timestamps sanitized", "missing"),
    ("R-09", "Evidence", "How idle was determined status label or UI or process state", "missing"),
    ("R-10", "Evidence", "Screenshot or recording or note that none exists", "missing"),
    ("R-11", "Reproduction attempt", "Exact steps to reproduce in order from clean state", "missing"),
    ("R-12", "Reproduction attempt", "Expected behaviour versus observed behaviour separately", "missing"),
    ("R-13", "Reproduction attempt", "Frequency always or sometimes or once and follow-up runs", "missing"),
    ("R-14", "Reproduction attempt", "Whether second machine or user or session shows same", "missing"),
    ("R-15", "Close-out", "What rules out benign explanation or not checked", "missing"),
]

FIELDNAMES = ["issue_number", "title", "state", "url", "author", "labels",
              "comments", "created_at", "updated_at", "source", "repro_id",
              "category", "checklist_item", "status"]


def build_rows():
    rows = []
    for repro_id, category, item, status in REPRO_ITEMS:
        row = dict(ISSUE)
        row.update({"repro_id": repro_id, "category": category,
                    "checklist_item": item, "status": status})
        rows.append(row)
    return rows


def rows_to_csv(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDNAMES, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def write_csv(path, rows=None):
    text = rows_to_csv(build_rows() if rows is None else rows)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return text


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate CSV dataset for herdr issue 5799.")
    parser.add_argument("--out", help="write CSV to this file instead of stdout")
    args = parser.parse_args(argv)
    text = rows_to_csv(build_rows())
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
