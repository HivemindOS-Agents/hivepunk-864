#!/usr/bin/env python3
"""Offline self-test for herdr-5799-repro-checklist.

Runs this folder's own generator and renderer on the committed CSV and
synthetic temp files, compares output with expectations. No network.
Exits 0 only when every check passes.
"""
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "app"))
import make_dataset as md  # noqa: E402
import publish_preflight as pp  # noqa: E402
import render_checklist as rc  # noqa: E402

SCRIPT = os.path.join(ROOT, "make_dataset.py")
CSV_PATH = os.path.join(ROOT, "data", "herdr_5799_repro_checklist.csv")
README_PATH = os.path.join(ROOT, "README.md")
RENDER = os.path.join(ROOT, "app", "render_checklist.py")
EXPECTED_IDS = ["R-%02d" % i for i in range(1, 16)]
LINE_RE = re.compile(r"^- \[ \] (R-\d{2}) \(([^)]+)\) (\S.*)$")


def digest(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main():
    failures = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failures.append(name)

    rows = md.rows()
    check("generator has 15 rows", len(rows) == 15)
    check("generator ids in order", [r["repro_id"] for r in rows] == EXPECTED_IDS)
    check("generator output header",
          md.render_csv().splitlines()[0].startswith("issue_number,"))

    before = digest(CSV_PATH)
    text = rc.render(rc.load_rows())
    after = digest(CSV_PATH)
    check("CSV unchanged by rendering", before == after)
    check("committed CSV matches generator bytes",
          open(CSV_PATH, "rb").read() == md.render_csv().encode("utf-8"))

    lines = text.splitlines()
    items = [ln for ln in lines if ln.startswith("- [")]
    check("task-list has 15 items", len(items) == 15)
    parsed = [LINE_RE.match(ln) for ln in items]
    check("every item is a valid '- [ ] R-NN (Cat) text' line",
          all(parsed))
    if all(parsed):
        check("item ids R-01..R-15 in order",
              [m.group(1) for m in parsed] == EXPECTED_IDS)
        check("item categories match CSV",
              [m.group(2) for m in parsed] == [r["category"] for r in rows])
        check("item text matches CSV checklist_item",
              [m.group(3) for m in parsed] ==
              [r["checklist_item"] for r in rows])
    check("no checked boxes", "- [x]" not in text)
    check("no triple-backtick fences", ("`" * 3) not in text)
    check("header names issue 5799", "5799" in text.splitlines()[0])
    check("header cites the issue url",
          "https://github.com/herdrdev/herdr/issues/5799" in text)

    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "checklist.md")
        proc = subprocess.run([sys.executable, RENDER, out],
                              capture_output=True, text=True)
        check("render CLI exits 0", proc.returncode == 0)
        check("render CLI stdout matches render()", proc.stdout == text)
        check("render CLI wrote the file",
              os.path.exists(out) and open(out, encoding="utf-8").read() == text)
        proc2 = subprocess.run([sys.executable, RENDER],
                               capture_output=True, text=True)
        check("render CLI without args exits 0", proc2.returncode == 0)
        check("render CLI without args prints list",
              proc2.stdout == text)

    check("CSV still unchanged after CLI runs", digest(CSV_PATH) == before)

    with open(CSV_PATH, encoding="utf-8", newline="") as fh:
        committed = list(csv.DictReader(fh))
    check("committed CSV still 15 rows", len(committed) == 15)
    check("committed CSV equals generator rows", committed == rows)

    app_json = os.path.join(ROOT, "app", "app.json")
    check("app/app.json still parses",
          isinstance(json.loads(open(app_json, encoding="utf-8").read()), dict))

    man = pp.manifest()
    check("preflight ready", man["ready"] is True)
    check("preflight dataset id",
          man["dataset_id"] == "hivepunk-864-6951a40d/herdr-5799-repro-checklist")
    check("preflight dataset url",
          man["dataset_url"] == "https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-repro-checklist")
    check("preflight lists exactly CSV and README",
          [f["path"] for f in man["files"]] == [pp.CSV_REL, pp.README_REL])
    if len(man["files"]) == 2:
        check("preflight CSV hash matches file",
              man["files"][0]["sha256"] == digest(CSV_PATH))
        check("preflight README hash matches file",
              man["files"][1]["sha256"] == digest(README_PATH))
        check("preflight CSV size matches file",
              man["files"][0]["bytes"] == os.path.getsize(CSV_PATH))
    check("preflight csv_rows 15", man["csv_rows"] == 15)
    check("preflight front matter ok", man["front_matter_ok"] is True)
    check("preflight no errors", man["errors"] == [])
    proc3 = subprocess.run([sys.executable, os.path.join(ROOT, "publish_preflight.py")],
                           capture_output=True, text=True)
    check("preflight CLI exits 0", proc3.returncode == 0)
    try:
        cli_man = json.loads(proc3.stdout)
        check("preflight CLI JSON ready", cli_man["ready"] is True)
    except Exception:
        check("preflight CLI JSON parses and ready", False)
    check("CSV unchanged by preflight", digest(CSV_PATH) == before)

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
