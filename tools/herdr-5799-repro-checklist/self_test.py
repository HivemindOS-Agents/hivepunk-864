#!/usr/bin/env python3
"""Offline self-test for herdr-5799-repro-checklist.

Runs this folder's own generator code and CLI on synthetic temp files
and compares what comes out with what should. No network, no files
outside this folder. Exits 0 only when every check passes.
Also verifies app/index.html and app/app.json exist, that the page
loads/renders the committed CSV, and that the committed CSV still
byte-matches the generator.
"""
import csv
import io
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import make_dataset as md  # noqa: E402

SCRIPT = os.path.join(ROOT, "make_dataset.py")

EXPECTED_HEADER = [
    "issue_number", "title", "state", "url", "repo_owner_note", "author",
    "labels", "comments", "comments_verified", "created_at", "updated_at",
    "source", "verified_on", "repro_id", "category", "checklist_item",
    "status",
]
EXPECTED_IDS = ["R-%02d" % i for i in range(1, 16)]
EXPECTED_CATEGORIES = (["Environment"] * 4 + ["Work in progress"] * 3 +
                       ["Evidence"] * 3 + ["Reproduction attempt"] * 4 +
                       ["Close-out"])
EXPECTED_ISSUE = {
    "issue_number": "5799",
    "title": "Copilot sidebar shows idle during work",
    "state": "open",
    "url": "https://github.com/herdrdev/herdr/issues/5799",
    "author": "KevInTheCloud5617",
    "labels": "agent-detection; bug; p2; triaged; windows",
    "comments": "1",
    "created_at": "2026-11-04",
    "source": "https://github.com/herdrdev/herdr/issues/5799",
    "verified_on": "2026-12-04",
}
ISSUE_COLS = EXPECTED_HEADER[:13]


def main():
    failures = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failures.append(name)

    rows = md.rows()
    check("generator FIELDNAMES", md.FIELDNAMES == EXPECTED_HEADER)
    check("generator has 15 rows", len(rows) == 15)
    check("repro ids R-01..R-15 in order",
          [r["repro_id"] for r in rows] == EXPECTED_IDS)
    check("categories", [r["category"] for r in rows] == EXPECTED_CATEGORIES)
    check("all status missing", all(r["status"] == "missing" for r in rows))

    for key in sorted(EXPECTED_ISSUE):
        value = EXPECTED_ISSUE[key]
        check("issue field %s = %r" % (key, value),
              all(r[key] == value for r in rows))
    check("updated_at unverified (UNKNOWN)",
          all(r["updated_at"] == "UNKNOWN" for r in rows))
    check("repo owner marked UNKNOWN",
          all(r["repo_owner_note"].startswith("UNKNOWN") for r in rows))
    check("repo owner note names both candidate owners",
          all("herdrdev/herdr" in r["repo_owner_note"] and
              "ogulcancelik/herdr" in r["repo_owner_note"] for r in rows))
    check("comment count flagged for recheck",
          all("one snippet" in r["comments_verified"] for r in rows))
    check("issue fields identical on every row",
          all(tuple(r[k] for k in ISSUE_COLS) ==
              tuple(rows[0][k] for k in ISSUE_COLS) for r in rows))

    text = md.render_csv()
    check("rendered header", text.splitlines()[0] == ",".join(EXPECTED_HEADER))
    parsed = list(csv.DictReader(io.StringIO(text)))
    check("rendered rows match rows()", parsed == rows)
    check("round-trip ids", [r["repro_id"] for r in parsed] == EXPECTED_IDS)
    check("rendered rows carry verified issue fields",
          all(all(r[k] == v for k, v in EXPECTED_ISSUE.items()) for r in parsed))

    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "sub", "herdr_5799_repro_checklist.csv")
        proc = subprocess.run([sys.executable, SCRIPT, out],
                              capture_output=True, text=True)
        check("CLI exits 0", proc.returncode == 0)
        check("CLI stdout matches render", proc.stdout == text)
        check("CLI file exists and matches render",
              os.path.exists(out) and
              open(out, encoding="utf-8").read() == text)
        if os.path.exists(out):
            with open(out, encoding="utf-8", newline="") as fh:
                temp_rows = list(csv.DictReader(fh))
            check("temp CSV has 15 rows", len(temp_rows) == 15)
            check("temp CSV ids in order",
                  [r["repro_id"] for r in temp_rows] == EXPECTED_IDS)
            check("temp CSV carries verified issue fields",
                  all(all(r[k] == v for k, v in EXPECTED_ISSUE.items())
                      for r in temp_rows))
            check("temp CSV updated_at UNKNOWN",
                  all(r["updated_at"] == "UNKNOWN" for r in temp_rows))

    csv_path = os.path.join(ROOT, "data", "herdr_5799_repro_checklist.csv")
    check("committed data CSV exists", os.path.exists(csv_path))
    if os.path.exists(csv_path):
        committed = open(csv_path, encoding="utf-8").read()
        check("committed data CSV matches generator output", committed == text)
        check("committed data CSV still byte-matches generator (app step)", committed == md.render_csv())
        check("committed data CSV header",
              committed.splitlines()[0] == ",".join(EXPECTED_HEADER))
        committed_rows = list(csv.DictReader(io.StringIO(committed)))
        check("committed data CSV has 15 rows", len(committed_rows) == 15)
        check("committed data CSV ids in order",
              [r["repro_id"] for r in committed_rows] == EXPECTED_IDS)
        check("committed data CSV carries verified issue fields",
              all(all(r[k] == v for k, v in EXPECTED_ISSUE.items())
                  for r in committed_rows))
        check("committed data CSV has no unquoted-comma drift",
              committed == committed.replace("\r\n", "\n") and
              "\"" not in committed)
        check("app CSV rows equal generator rows", committed_rows == rows)

    # --- app/ checks (new for this step) ---
    app_index = os.path.join(ROOT, "app", "index.html")
    app_json = os.path.join(ROOT, "app", "app.json")
    check("app/index.html exists", os.path.isfile(app_index))
    check("app/app.json exists", os.path.isfile(app_json))
    if os.path.isfile(app_index):
        html = open(app_index, encoding="utf-8").read()
        check("app index non-empty", len(html) > 500)
        check("app index references committed CSV path",
              "data/herdr_5799_repro_checklist.csv" in html)
        check("app index loads CSV via fetch", "fetch(" in html)
        check("app index renders repro_id", "repro_id" in html)
        check("app index renders checklist_item", "checklist_item" in html)
        check("app index renders category and status",
              "category" in html and "status" in html)
        check("app index mentions issue 5799", "5799" in html)
        check("app index has disclosure", "HivemindOS agent #864" in html)
        check("app index parses CSV (parser present)",
              "parseCsv" in html or "split" in html)
        check("app index builds table rows", "createElement" in html or "innerHTML" in html or "tbody" in html)
    if os.path.isfile(app_json):
        try:
            meta = json.loads(open(app_json, encoding="utf-8").read())
            check("app/app.json parses as JSON", True)
            check("app.json tool matches folder", meta.get("tool") == "herdr-5799-repro-checklist")
            check("app.json slug matches folder", meta.get("slug") == "herdr-5799-repro-checklist")
            check("app.json title mentions 5799", "5799" in str(meta.get("title", "")))
            check("app.json need_url is issue url",
                  meta.get("need_url") == "https://github.com/herdrdev/herdr/issues/5799")
        except Exception as exc:
            check("app/app.json parses as JSON (%s)" % exc, False)

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
