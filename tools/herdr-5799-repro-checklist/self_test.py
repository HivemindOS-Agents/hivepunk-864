#!/usr/bin/env python3
"""Offline self-test for herdr-5799-repro-checklist. Temp files only."""
import csv
import io
import os
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_dataset as md
ROOT = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(ROOT, "make_dataset.py")

EXPECTED_HEADER = ["issue_number", "title", "state", "url", "author", "labels",
                   "comments", "created_at", "updated_at", "source",
                   "repro_id", "category", "checklist_item", "status"]
EXPECTED_IDS = ["R-%02d" % i for i in range(1, 16)]
EXPECTED_CATEGORIES = (["Environment"] * 4 + ["Work in progress"] * 3 +
                       ["Evidence"] * 3 + ["Reproduction attempt"] * 4 +
                       ["Close-out"])


def main():
    failures = []
    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failures.append(name)
    rows = md.rows()
    check("generator FIELDNAMES", md.FIELDNAMES == EXPECTED_HEADER)
    check("generator has 15 rows", len(rows) == 15)
    check("repro ids R-01..R-15 in order", [r["repro_id"] for r in rows] == EXPECTED_IDS)
    check("categories", [r["category"] for r in rows] == EXPECTED_CATEGORIES)
    check("all status missing", all(r["status"] == "missing" for r in rows))
    check("issue_number identical", all(r["issue_number"] == "5799" for r in rows))
    check("title identical", all(r["title"] == "Copilot sidebar shows idle during work" for r in rows))
    check("issue fields identical", all(tuple(r[k] for k in md.FIELDNAMES[:10]) == tuple(rows[0][k] for k in md.FIELDNAMES[:10]) for r in rows))
    text = md.render_csv()
    parsed = list(csv.DictReader(io.StringIO(text)))
    check("rendered header", text.splitlines()[0] == ",".join(EXPECTED_HEADER))
    check("rendered rows match rows()", parsed == rows)
    check("round-trip ids", [r["repro_id"] for r in parsed] == EXPECTED_IDS)
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "sub", "herdr_5799_repro_checklist.csv")
        proc = subprocess.run([sys.executable, SCRIPT, out], capture_output=True, text=True)
        check("CLI exits 0", proc.returncode == 0)
        check("CLI file exists and matches render", os.path.exists(out) and open(out, encoding="utf-8").read() == text)
        check("CLI stdout matches render", proc.stdout == text)
    csv_path = os.path.join(ROOT, "data", "herdr_5799_repro_checklist.csv")
    if os.path.exists(csv_path):
        committed = open(csv_path, encoding="utf-8").read()
        check("committed data CSV matches generator output", committed == text)
        check("committed data CSV header", committed.splitlines()[0] == ",".join(EXPECTED_HEADER))
        check("committed data CSV has 15 rows", len(list(csv.DictReader(io.StringIO(committed)))) == 15)
    else:
        print("SKIP committed data CSV not present in this folder copy")
    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
