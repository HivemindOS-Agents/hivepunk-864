#!/usr/bin/env python3
"""Offline self-test for make_dataset.py. No network, temp/committed files only.
Exits 0 only when every check passes."""
import csv
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_dataset as gen  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "herdr_5799_repro_checklist.csv")
EXPECTED_COLUMNS = ["issue_number", "title", "state", "url", "author", "labels", "comments", "created_at", "updated_at", "source", "repro_id", "category", "checklist_item", "status"]


def main():
    failures = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failures.append(name)

    rows = gen.build_rows()
    check("generator produces 15 rows", len(rows) == 15)
    check("generator FIELDNAMES match expected", gen.FIELDNAMES == EXPECTED_COLUMNS)
    check("repro ids are R-01..R-15 in order", [r["repro_id"] for r in rows] == ["R-%02d" % i for i in range(1, 16)])
    check("issue_number 5799 on every row", all(r["issue_number"] == "5799" for r in rows))
    check("title matches issue 5799", all(r["title"] == "Copilot sidebar shows idle during work" for r in rows))
    check("url matches issue 5799", all(r["url"] == "https://github.com/herdrdev/herdr/issues/5799" for r in rows))
    check("author matches", all(r["author"] == "KevInTheCloud5617" for r in rows))
    check("labels match", all(r["labels"] == "bug;windows;p2;agent-detection;triaged" for r in rows))
    check("status missing on every row", all(r["status"] == "missing" for r in rows))
    check("checklist items non-empty", all(bool(r["checklist_item"]) for r in rows))

    text = gen.rows_to_csv(rows)
    parsed = list(csv.DictReader(io.StringIO(text)))
    check("CSV round-trip preserves 15 rows", len(parsed) == 15)
    check("CSV round-trip preserves ids", [r["repro_id"] for r in parsed] == ["R-%02d" % i for i in range(1, 16)])
    check("CSV header matches expected columns", list(parsed[0].keys()) == EXPECTED_COLUMNS if parsed else False)

    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "out.csv")
        returned = gen.write_csv(out)
        check("write_csv returns same text as rows_to_csv", returned == text)
        with open(out, encoding="utf-8") as f:
            check("write_csv file matches generator output", f.read() == text)

    check("committed data file exists", os.path.isfile(DATA))
    if os.path.isfile(DATA):
        with open(DATA, encoding="utf-8") as f:
            committed_text = f.read()
        check("committed data CSV matches generator output", committed_text == text)
        committed = list(csv.DictReader(io.StringIO(committed_text)))
        check("committed data CSV header matches generator FIELDNAMES", list(committed[0].keys()) == gen.FIELDNAMES if committed else False)
        check("committed data CSV header matches expected columns", list(committed[0].keys()) == EXPECTED_COLUMNS if committed else False)
        check("committed data CSV has 15 rows", len(committed) == 15)
        check("committed data CSV repro ids are R-01..R-15 in order", [r["repro_id"] for r in committed] == ["R-%02d" % i for i in range(1, 16)])
        check("committed data CSV rows match generator output", committed == parsed)
        check("committed data CSV issue fields identical", all(r["issue_number"] == "5799" and r["title"] == "Copilot sidebar shows idle during work" for r in committed))

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
