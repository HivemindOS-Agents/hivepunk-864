#!/usr/bin/env python3
"""Offline self-test for herdr-5799-repro-checklist.

Runs this folder's own generator and renderer on the committed CSV and
synthetic temp files, compares output with expectations. No network.
Exits 0 only when every check passes.

Viewer note: app/index.html is checked offline only (static content plus
simulating its CSV-to-rows logic on the committed CSV). Live browser
rendering was not run and is marked untested.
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
import make_template as mt  # noqa: E402
import publish_preflight as pp  # noqa: E402
import render_checklist as rc  # noqa: E402
import summarize_checklist as sc  # noqa: E402
import validate_filled as vf  # noqa: E402

SCRIPT = os.path.join(ROOT, "make_dataset.py")
CSV_PATH = os.path.join(ROOT, "data", "herdr_5799_repro_checklist.csv")
README_PATH = os.path.join(ROOT, "README.md")
RENDER = os.path.join(ROOT, "app", "render_checklist.py")
INDEX_PATH = os.path.join(ROOT, "app", "index.html")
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

    check("viewer app/index.html exists", os.path.isfile(INDEX_PATH))
    html = ""
    if os.path.isfile(INDEX_PATH):
        html = open(INDEX_PATH, encoding="utf-8").read()
    check("viewer reads committed CSV path", "../data/herdr_5799_repro_checklist.csv" in html)
    check("viewer also tries fallback CSV path", "data/herdr_5799_repro_checklist.csv" in html)
    check("viewer uses fetch", "fetch(CSV_URLS" in html)
    check("viewer has tbody target", "getElementById('tbody')" in html and 'id="tbody"' in html)
    check("viewer has table target", 'id="tbl"' in html)
    check("viewer renders repro_id column", "'repro_id'" in html)
    check("viewer renders category column", "'category'" in html)
    check("viewer renders checklist_item column", "'checklist_item'" in html)
    check("viewer renders status column", "'status'" in html)
    check("viewer expects R-01..R-15", "R-01..R-15" in html)
    check("viewer expects 15 rows", "=== 15" in html)
    check("viewer has noscript fallback naming CSV", "<noscript>" in html and "data/herdr_5799_repro_checklist.csv" in html)
    check("viewer parses CSV header generically", "header.forEach" in html)
    with open(CSV_PATH, encoding="utf-8", newline="") as fh:
        viewer_header = fh.readline().strip().split(",")
    viewer_rows = committed
    check("viewer header has repro_id", "repro_id" in viewer_header)
    check("viewer header has checklist_item", "checklist_item" in viewer_header)
    check("viewer would list 15 rows", len(viewer_rows) == 15)
    check("viewer rows ids R-01..R-15 in order", [r["repro_id"] for r in viewer_rows] == EXPECTED_IDS)
    check("viewer rows all have checklist_item", all(bool(r["checklist_item"].strip()) for r in viewer_rows))
    check("viewer rows checklist_items match generator", [r["checklist_item"] for r in viewer_rows] == [r["checklist_item"] for r in rows])
    check("viewer rows categories match generator", [r["category"] for r in viewer_rows] == [r["category"] for r in rows])
    check("viewer rows all status present", all(bool(r["status"].strip()) for r in viewer_rows))
    check("viewer rows all issue 5799", all(r["issue_number"] == "5799" for r in viewer_rows))
    check("viewer is not hard-coding row ids in HTML", "R-01" not in html or "R-01..R-15" in html)
    print("NOTE live browser rendering of app/index.html untested (offline static check only)")
    check("CSV unchanged by viewer checks", digest(CSV_PATH) == before)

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

    summ = sc.summarize(CSV_PATH)
    check("summary total_rows 15", summ["total_rows"] == 15)
    check("summary ids R-01..R-15", summ["ids"] == EXPECTED_IDS)
    check("summary ids_in_order", summ["ids_in_order"] is True)
    check("summary issues 5799 only", summ["issues"] == {"5799": 15})
    check("summary by_category counts",
          summ["by_category"] == {"Close-out": 1, "Environment": 4, "Evidence": 3, "Reproduction attempt": 4, "Work in progress": 3})
    check("summary by_status missing 15", summ["by_status"] == {"missing": 15})
    check("summary all_items_nonempty", summ["all_items_nonempty"] is True)
    proc4 = subprocess.run([sys.executable, os.path.join(ROOT, "summarize_checklist.py")],
                           capture_output=True, text=True)
    check("summary CLI exits 0", proc4.returncode == 0)
    try:
        cli_summ = json.loads(proc4.stdout)
        check("summary CLI JSON total 15", cli_summ["total_rows"] == 15)
        check("summary CLI JSON categories", cli_summ["by_category"]["Environment"] == 4)
    except Exception:
        check("summary CLI JSON parses", False)
    proc5 = subprocess.run([sys.executable, os.path.join(ROOT, "summarize_checklist.py"), os.path.join(ROOT, "nope.csv")],
                           capture_output=True, text=True)
    check("summary CLI missing file exits 2", proc5.returncode == 2)
    with tempfile.TemporaryDirectory() as d:
        bad = os.path.join(d, "bad.csv")
        open(bad, "w", encoding="utf-8").write("a,b\n1,2\n")
        proc6 = subprocess.run([sys.executable, os.path.join(ROOT, "summarize_checklist.py"), bad],
                               capture_output=True, text=True)
        check("summary CLI bad columns exits 2", proc6.returncode == 2)
    check("CSV unchanged by summary checks", digest(CSV_PATH) == before)

    # --- Template maker + validator checks (offline) ---
    tpl_text = mt.render_template(CSV_PATH)
    tpl_rows = list(csv.DictReader(io.StringIO(tpl_text, newline="")))
    check("template has 15 rows", len(tpl_rows) == 15)
    check("template ids R-01..R-15 in order", [r["repro_id"] for r in tpl_rows] == EXPECTED_IDS)
    check("template statuses all blank", all(r["status"] == "" for r in tpl_rows))
    check("template categories copied", [r["category"] for r in tpl_rows] == [r["category"] for r in committed])
    check("template checklist_items copied", [r["checklist_item"] for r in tpl_rows] == [r["checklist_item"] for r in committed])
    check("template keeps core columns", all(c in tpl_text.splitlines()[0] for c in mt.REQUIRED))
    rep_blank = vf.validate_text(tpl_text)
    check("validate template reports 15 still missing", rep_blank["still_missing_count"] == 15 and rep_blank["still_missing"] == EXPECTED_IDS)
    check("validate template not ok", rep_blank["ok"] is False)
    done_rows = [dict(r, status="done") for r in tpl_rows]
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=list(tpl_rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(done_rows)
    done_text = buf.getvalue()
    rep_done = vf.validate_text(done_text)
    check("validate all-done ok", rep_done["ok"] is True and rep_done["still_missing_count"] == 0)
    with tempfile.TemporaryDirectory() as d:
        tpl_path = os.path.join(d, "filled.csv")
        open(tpl_path, "w", encoding="utf-8", newline="").write(tpl_text)
        proc7 = subprocess.run([sys.executable, os.path.join(ROOT, "validate_filled.py"), tpl_path], capture_output=True, text=True)
        check("validate CLI template exits 1", proc7.returncode == 1)
        try:
            check("validate CLI template JSON 15 missing", json.loads(proc7.stdout)["still_missing_count"] == 15)
        except Exception:
            check("validate CLI template JSON parses", False)
        done_path = os.path.join(d, "done.csv")
        open(done_path, "w", encoding="utf-8", newline="").write(done_text)
        proc8 = subprocess.run([sys.executable, os.path.join(ROOT, "validate_filled.py"), done_path], capture_output=True, text=True)
        check("validate CLI all-done exits 0", proc8.returncode == 0)
        proc9 = subprocess.run([sys.executable, os.path.join(ROOT, "make_template.py"), "-o", os.path.join(d, "out.csv")], capture_output=True, text=True)
        check("template CLI exits 0 and writes file", proc9.returncode == 0 and open(os.path.join(d, "out.csv"), encoding="utf-8").read() == tpl_text)
        proc10 = subprocess.run([sys.executable, os.path.join(ROOT, "make_template.py"), os.path.join(ROOT, "nope.csv")], capture_output=True, text=True)
        check("template CLI missing file exits 2", proc10.returncode == 2)
        bad2 = os.path.join(d, "bad2.csv")
        open(bad2, "w", encoding="utf-8").write("a,b\n1,2\n")
        proc11 = subprocess.run([sys.executable, os.path.join(ROOT, "make_template.py"), bad2], capture_output=True, text=True)
        check("template CLI bad columns exits 2", proc11.returncode == 2)
        proc12 = subprocess.run([sys.executable, os.path.join(ROOT, "validate_filled.py"), os.path.join(ROOT, "nope.csv")], capture_output=True, text=True)
        check("validate CLI missing file exits 2", proc12.returncode == 2)
    check("CSV unchanged by template checks", digest(CSV_PATH) == before)
    print("NOTE Hugging Face publish and live browser rendering untested; no live URL claimed")

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
