#!/usr/bin/env python3
"""Offline self-test for herdr-5799-repro-checklist. No network."""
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
import export_open as eo  # noqa: E402
import make_dataset as md  # noqa: E402
import make_template as mt  # noqa: E402
import next_item as ni  # noqa: E402
import progress_report as pr  # noqa: E402
import publish_preflight as pp  # noqa: E402
import render_checklist as rc  # noqa: E402
import status_table as st  # noqa: E402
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
    check("generator output header", md.render_csv().splitlines()[0].startswith("issue_number,"))
    before = digest(CSV_PATH)
    text = rc.render(rc.load_rows())
    check("CSV unchanged by rendering", digest(CSV_PATH) == before)
    check("committed CSV matches generator bytes", open(CSV_PATH, "rb").read() == md.render_csv().encode("utf-8"))
    lines = text.splitlines()
    items = [ln for ln in lines if ln.startswith("- [")]
    check("task-list has 15 items", len(items) == 15)
    parsed = [LINE_RE.match(ln) for ln in items]
    check("every item valid", all(parsed))
    if all(parsed):
        check("item ids in order", [m.group(1) for m in parsed] == EXPECTED_IDS)
        check("item categories match CSV", [m.group(2) for m in parsed] == [r["category"] for r in rows])
        check("item text matches CSV", [m.group(3) for m in parsed] == [r["checklist_item"] for r in rows])
    check("no checked boxes", "- [x]" not in text)
    check("no triple-backtick fences", ("`" * 3) not in text)
    check("header names issue 5799", "5799" in text.splitlines()[0])
    check("header cites issue url", "https://github.com/herdrdev/herdr/issues/5799" in text)
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "checklist.md")
        proc = subprocess.run([sys.executable, RENDER, out], capture_output=True, text=True)
        check("render CLI exits 0", proc.returncode == 0)
        check("render CLI stdout matches", proc.stdout == text)
        check("render CLI wrote file", os.path.exists(out) and open(out, encoding="utf-8").read() == text)
        proc2 = subprocess.run([sys.executable, RENDER], capture_output=True, text=True)
        check("render CLI no args exits 0", proc2.returncode == 0)
        check("render CLI no args prints list", proc2.stdout == text)
    check("CSV unchanged after CLI", digest(CSV_PATH) == before)
    with open(CSV_PATH, encoding="utf-8", newline="") as fh:
        committed = list(csv.DictReader(fh))
    check("committed CSV 15 rows equals generator", len(committed) == 15 and committed == rows)
    app_json = os.path.join(ROOT, "app", "app.json")
    check("app.json parses", isinstance(json.loads(open(app_json, encoding="utf-8").read()), dict))
    check("viewer exists", os.path.isfile(INDEX_PATH))
    html = open(INDEX_PATH, encoding="utf-8").read() if os.path.isfile(INDEX_PATH) else ""
    check("viewer reads committed CSV", "../data/herdr_5799_repro_checklist.csv" in html)
    check("viewer fallback CSV", "data/herdr_5799_repro_checklist.csv" in html)
    check("viewer uses fetch", "fetch(CSV_URLS" in html)
    check("viewer tbody", "getElementById('tbody')" in html and 'id="tbody"' in html)
    check("viewer table", 'id="tbl"' in html)
    for col in ("repro_id", "category", "checklist_item", "status"):
        check("viewer renders " + col, ("'%s'" % col) in html)
    check("viewer expects R-01..R-15", "R-01..R-15" in html)
    check("viewer expects 15 rows", "=== 15" in html)
    check("viewer noscript", "<noscript>" in html and "data/herdr_5799_repro_checklist.csv" in html)
    check("viewer header generic", "header.forEach" in html)
    check("viewer rows 15 ids order", [r["repro_id"] for r in committed] == EXPECTED_IDS)
    check("viewer rows items match", [r["checklist_item"] for r in committed] == [r["checklist_item"] for r in rows])
    check("viewer rows cats match", [r["category"] for r in committed] == [r["category"] for r in rows])
    check("viewer rows status present", all(bool(r["status"].strip()) for r in committed))
    check("viewer rows issue 5799", all(r["issue_number"] == "5799" for r in committed))
    print("NOTE live browser rendering untested (offline static check only)")
    check("CSV unchanged by viewer", digest(CSV_PATH) == before)
    man = pp.manifest()
    check("preflight ready", man["ready"] is True)
    check("preflight dataset id", man["dataset_id"] == "hivepunk-864-6951a40d/herdr-5799-repro-checklist")
    check("preflight dataset url", man["dataset_url"] == "https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-repro-checklist")
    check("preflight exactly CSV+README", [f["path"] for f in man["files"]] == [pp.CSV_REL, pp.README_REL])
    if len(man["files"]) == 2:
        check("preflight CSV hash", man["files"][0]["sha256"] == digest(CSV_PATH))
        check("preflight README hash", man["files"][1]["sha256"] == digest(README_PATH))
        check("preflight CSV size", man["files"][0]["bytes"] == os.path.getsize(CSV_PATH))
    check("preflight csv_rows 15", man["csv_rows"] == 15)
    check("preflight front matter ok", man["front_matter_ok"] is True)
    check("preflight no errors", man["errors"] == [])
    proc3 = subprocess.run([sys.executable, os.path.join(ROOT, "publish_preflight.py")], capture_output=True, text=True)
    check("preflight CLI exits 0", proc3.returncode == 0)
    try:
        check("preflight CLI JSON ready", json.loads(proc3.stdout)["ready"] is True)
    except Exception:
        check("preflight CLI JSON parses", False)
    check("CSV unchanged by preflight", digest(CSV_PATH) == before)
    summ = sc.summarize(CSV_PATH)
    check("summary total 15", summ["total_rows"] == 15)
    check("summary ids", summ["ids"] == EXPECTED_IDS)
    check("summary ids_in_order", summ["ids_in_order"] is True)
    check("summary issues", summ["issues"] == {"5799": 15})
    check("summary by_category", summ["by_category"] == {"Close-out": 1, "Environment": 4, "Evidence": 3, "Reproduction attempt": 4, "Work in progress": 3})
    check("summary by_status", summ["by_status"] == {"missing": 15})
    check("summary all_items_nonempty", summ["all_items_nonempty"] is True)
    proc4 = subprocess.run([sys.executable, os.path.join(ROOT, "summarize_checklist.py")], capture_output=True, text=True)
    check("summary CLI exits 0", proc4.returncode == 0)
    try:
        cs = json.loads(proc4.stdout)
        check("summary CLI JSON total 15", cs["total_rows"] == 15)
        check("summary CLI JSON categories", cs["by_category"]["Environment"] == 4)
    except Exception:
        check("summary CLI JSON parses", False)
    proc5 = subprocess.run([sys.executable, os.path.join(ROOT, "summarize_checklist.py"), os.path.join(ROOT, "nope.csv")], capture_output=True, text=True)
    check("summary CLI missing exits 2", proc5.returncode == 2)
    with tempfile.TemporaryDirectory() as d:
        bad = os.path.join(d, "bad.csv")
        open(bad, "w", encoding="utf-8").write("a,b\n1,2\n")
        proc6 = subprocess.run([sys.executable, os.path.join(ROOT, "summarize_checklist.py"), bad], capture_output=True, text=True)
        check("summary CLI bad columns exits 2", proc6.returncode == 2)
    check("CSV unchanged by summary", digest(CSV_PATH) == before)
    tpl_text = mt.render_template(CSV_PATH)
    tpl_rows = list(csv.DictReader(io.StringIO(tpl_text, newline="")))
    check("template 15 rows", len(tpl_rows) == 15)
    check("template ids order", [r["repro_id"] for r in tpl_rows] == EXPECTED_IDS)
    check("template statuses blank", all(r["status"] == "" for r in tpl_rows))
    check("template cats copied", [r["category"] for r in tpl_rows] == [r["category"] for r in committed])
    check("template items copied", [r["checklist_item"] for r in tpl_rows] == [r["checklist_item"] for r in committed])
    check("template core columns", all(c in tpl_text.splitlines()[0] for c in mt.REQUIRED))
    rep_blank = vf.validate_text(tpl_text)
    check("validate template 15 missing", rep_blank["still_missing_count"] == 15 and rep_blank["still_missing"] == EXPECTED_IDS)
    check("validate template not ok", rep_blank["ok"] is False)
    done_rows = [dict(r, status="done") for r in tpl_rows]
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=list(tpl_rows[0].keys()), lineterminator="\n")
    w.writeheader(); w.writerows(done_rows); done_text = buf.getvalue()
    rep_done = vf.validate_text(done_text)
    check("validate all-done ok", rep_done["ok"] is True and rep_done["still_missing_count"] == 0)
    with tempfile.TemporaryDirectory() as d:
        tpl_path = os.path.join(d, "filled.csv")
        open(tpl_path, "w", encoding="utf-8", newline="").write(tpl_text)
        proc7 = subprocess.run([sys.executable, os.path.join(ROOT, "validate_filled.py"), tpl_path], capture_output=True, text=True)
        check("validate CLI template exits 1", proc7.returncode == 1)
        try:
            check("validate CLI JSON 15 missing", json.loads(proc7.stdout)["still_missing_count"] == 15)
        except Exception:
            check("validate CLI JSON parses", False)
        done_path = os.path.join(d, "done.csv")
        open(done_path, "w", encoding="utf-8", newline="").write(done_text)
        proc8 = subprocess.run([sys.executable, os.path.join(ROOT, "validate_filled.py"), done_path], capture_output=True, text=True)
        check("validate CLI all-done exits 0", proc8.returncode == 0)
        proc9 = subprocess.run([sys.executable, os.path.join(ROOT, "make_template.py"), "-o", os.path.join(d, "out.csv")], capture_output=True, text=True)
        check("template CLI exits 0 writes file", proc9.returncode == 0 and open(os.path.join(d, "out.csv"), encoding="utf-8").read() == tpl_text)
        proc10 = subprocess.run([sys.executable, os.path.join(ROOT, "make_template.py"), os.path.join(ROOT, "nope.csv")], capture_output=True, text=True)
        check("template CLI missing exits 2", proc10.returncode == 2)
        bad2 = os.path.join(d, "bad2.csv"); open(bad2, "w", encoding="utf-8").write("a,b\n1,2\n")
        proc11 = subprocess.run([sys.executable, os.path.join(ROOT, "make_template.py"), bad2], capture_output=True, text=True)
        check("template CLI bad columns exits 2", proc11.returncode == 2)
        proc12 = subprocess.run([sys.executable, os.path.join(ROOT, "validate_filled.py"), os.path.join(ROOT, "nope.csv")], capture_output=True, text=True)
        check("validate CLI missing exits 2", proc12.returncode == 2)
    check("CSV unchanged by template", digest(CSV_PATH) == before)
    rep_p = pr.report_from_text(tpl_text)
    md_p = pr.render_report(rep_p)
    check("progress template total 15", rep_p["total_rows"] == 15)
    check("progress template still_missing 15", rep_p["still_missing_count"] == 15)
    check("progress template complete 0", rep_p["complete_count"] == 0)
    check("progress template lists all ids", [e["repro_id"] for e in rep_p["still_missing"]] == EXPECTED_IDS)
    check("progress md has heading", "# herdr #5799 repro checklist" in md_p)
    check("progress md lists R-07 unchecked", "- [ ] R-07" in md_p)
    check("progress md counts", "Still missing: 15" in md_p and "Complete (done/n/a): 0" in md_p)
    check("progress md no triple backticks", ("`" * 3) not in md_p)
    rep_pd = pr.report_from_text(done_text)
    md_pd = pr.render_report(rep_pd)
    check("progress all-done complete 15", rep_pd["complete_count"] == 15 and rep_pd["still_missing_count"] == 0)
    check("progress all-done md checked", "- [x] R-15" in md_pd and "None." in md_pd)
    bad_rows = [dict(r) for r in tpl_rows]; bad_rows[2]["status"] = "in-progress"
    buf2 = io.StringIO(newline=""); w2 = csv.DictWriter(buf2, fieldnames=list(tpl_rows[0].keys()), lineterminator="\n"); w2.writeheader(); w2.writerows(bad_rows)
    rep_pb = pr.report_from_text(buf2.getvalue())
    check("progress bad status unknown 1", rep_pb["unknown_count"] == 1 and rep_pb["unknown"][0]["repro_id"] == "R-03")
    check("progress bad status md flagged", "R-03: in-progress" in pr.render_report(rep_pb))
    with tempfile.TemporaryDirectory() as d:
        tpl_path2 = os.path.join(d, "filled.csv"); open(tpl_path2, "w", encoding="utf-8", newline="").write(tpl_text)
        out_md = os.path.join(d, "report.md")
        proc13 = subprocess.run([sys.executable, os.path.join(ROOT, "progress_report.py"), tpl_path2, "-o", out_md], capture_output=True, text=True)
        check("progress CLI exits 0 writes file", proc13.returncode == 0 and os.path.exists(out_md) and open(out_md, encoding="utf-8").read() == md_p)
        check("progress CLI stdout matches", proc13.stdout == md_p)
        proc14 = subprocess.run([sys.executable, os.path.join(ROOT, "progress_report.py"), os.path.join(ROOT, "nope.csv")], capture_output=True, text=True)
        check("progress CLI missing exits 2", proc14.returncode == 2)
        bad3 = os.path.join(d, "bad3.csv"); open(bad3, "w", encoding="utf-8").write("a,b\n1,2\n")
        proc15 = subprocess.run([sys.executable, os.path.join(ROOT, "progress_report.py"), bad3], capture_output=True, text=True)
        check("progress CLI bad columns exits 2", proc15.returncode == 2)
    check("CSV unchanged by progress", digest(CSV_PATH) == before)
    rep_s = st.table_from_text(tpl_text)
    md_s = st.render_table(rep_s)
    check("status table total 15", rep_s["total_rows"] == 15 and rep_s["total"]["total"] == 15)
    check("status table by_category totals", {b["category"]: b["total"] for b in rep_s["by_category"]} == {"Close-out": 1, "Environment": 4, "Evidence": 3, "Reproduction attempt": 4, "Work in progress": 3})
    check("status table sorted categories", [b["category"] for b in rep_s["by_category"]] == sorted(b["category"] for b in rep_s["by_category"]))
    check("status table template missing 15", rep_s["total"]["still_missing"] == 15 and rep_s["total"]["complete"] == 0 and rep_s["total"]["unknown"] == 0)
    check("status table md heading", "# herdr #5799 repro checklist" in md_s)
    check("status table md TOTAL row", "| TOTAL | 15 | 0 | 15 | 0 |" in md_s)
    check("status table md Environment row", "| Environment | 4 | 0 | 4 | 0 |" in md_s)
    check("status table md no triple backticks", ("`" * 3) not in md_s)
    rep_sd = st.table_from_text(done_text)
    md_sd = st.render_table(rep_sd)
    check("status table all-done complete 15", rep_sd["total"]["complete"] == 15 and rep_sd["total"]["still_missing"] == 0)
    check("status table all-done md dash", "| TOTAL | 15 | 15 | 0 | 0 | — |" in md_sd)
    rep_sb = st.table_from_text(buf2.getvalue())
    check("status table bad status unknown 1", rep_sb["total"]["unknown"] == 1 and "R-03" in rep_sb["total"]["outstanding"])
    with tempfile.TemporaryDirectory() as d:
        tpl_path3 = os.path.join(d, "filled.csv"); open(tpl_path3, "w", encoding="utf-8", newline="").write(tpl_text)
        out_s = os.path.join(d, "table.md")
        proc16 = subprocess.run([sys.executable, os.path.join(ROOT, "status_table.py"), tpl_path3, "-o", out_s], capture_output=True, text=True)
        check("status table CLI exits 0 writes file", proc16.returncode == 0 and os.path.exists(out_s) and open(out_s, encoding="utf-8").read() == md_s)
        check("status table CLI stdout matches", proc16.stdout == md_s)
        proc17 = subprocess.run([sys.executable, os.path.join(ROOT, "status_table.py")], capture_output=True, text=True)
        check("status table CLI no args exits 0", proc17.returncode == 0 and "| TOTAL | 15 |" in proc17.stdout)
        proc18 = subprocess.run([sys.executable, os.path.join(ROOT, "status_table.py"), os.path.join(ROOT, "nope.csv")], capture_output=True, text=True)
        check("status table CLI missing exits 2", proc18.returncode == 2)
        bad4 = os.path.join(d, "bad4.csv"); open(bad4, "w", encoding="utf-8").write("a,b\n1,2\n")
        proc19 = subprocess.run([sys.executable, os.path.join(ROOT, "status_table.py"), bad4], capture_output=True, text=True)
        check("status table CLI bad columns exits 2", proc19.returncode == 2)
    check("CSV unchanged by status table", digest(CSV_PATH) == before)
    open_tpl = eo.open_rows_from_text(tpl_text)
    check("export template 15 open", [r["repro_id"] for r in open_tpl] == EXPECTED_IDS)
    check("export ids template", eo.render_export(open_tpl, "ids") == "".join(i + "\n" for i in EXPECTED_IDS))
    tsv_tpl = eo.render_export(open_tpl, "tsv")
    check("export tsv header", tsv_tpl.splitlines()[0] == "repro_id\tcategory\tchecklist_item\tstatus")
    check("export tsv 16 lines", len(tsv_tpl.splitlines()) == 16 and tsv_tpl.splitlines()[1].startswith("R-01\t"))
    list_tpl = eo.render_export(open_tpl, "list")
    check("export list 15 items", len(list_tpl.splitlines()) == 15 and list_tpl.splitlines()[0].startswith("- [ ] R-01 ("))
    check("export done empty ids", eo.render_export(eo.open_rows_from_text(done_text), "ids") == "")
    check("export done tsv header only", eo.render_export(eo.open_rows_from_text(done_text), "tsv") == "repro_id\tcategory\tchecklist_item\tstatus\n")
    open_bad = eo.open_rows_from_text(buf2.getvalue())
    check("export bad status not open", "R-03" not in [r["repro_id"] for r in open_bad] and len(open_bad) == 14)
    check("export bad status unknown 1", [r["repro_id"] for r in eo.unknown_rows_from_text(buf2.getvalue())] == ["R-03"])
    check("export bad status not in list", "R-03" not in eo.render_export(open_bad, "list") and len(eo.render_export(open_bad, "list").splitlines()) == 14)
    with tempfile.TemporaryDirectory() as d:
        tpl_path4 = os.path.join(d, "filled.csv"); open(tpl_path4, "w", encoding="utf-8", newline="").write(tpl_text)
        out_e = os.path.join(d, "open.tsv")
        proc20 = subprocess.run([sys.executable, os.path.join(ROOT, "export_open.py"), tpl_path4, "--format", "tsv", "-o", out_e], capture_output=True, text=True)
        check("export CLI tsv exits 0 writes file", proc20.returncode == 0 and os.path.exists(out_e) and open(out_e, encoding="utf-8").read() == tsv_tpl)
        check("export CLI stdout matches", proc20.stdout == tsv_tpl)
        proc21 = subprocess.run([sys.executable, os.path.join(ROOT, "export_open.py")], capture_output=True, text=True)
        check("export CLI no args exits 0", proc21.returncode == 0 and proc21.stdout.splitlines()[0] == "R-01" and len(proc21.stdout.splitlines()) == 15)
        proc22 = subprocess.run([sys.executable, os.path.join(ROOT, "export_open.py"), os.path.join(ROOT, "nope.csv")], capture_output=True, text=True)
        check("export CLI missing exits 2", proc22.returncode == 2)
        bad5 = os.path.join(d, "bad5.csv"); open(bad5, "w", encoding="utf-8").write("a,b\n1,2\n")
        proc23 = subprocess.run([sys.executable, os.path.join(ROOT, "export_open.py"), bad5], capture_output=True, text=True)
        check("export CLI bad columns exits 2", proc23.returncode == 2)
        proc24 = subprocess.run([sys.executable, os.path.join(ROOT, "export_open.py"), tpl_path4, "--format", "bogus"], capture_output=True, text=True)
        check("export CLI bad format exits 2", proc24.returncode == 2)
    check("CSV unchanged by export", digest(CSV_PATH) == before)
    nxt = ni.next_item_from_text(tpl_text)
    check("next template is R-01", nxt is not None and nxt["repro_id"] == "R-01")
    check("next template fields", nxt["category"] == tpl_rows[0]["category"] and nxt["checklist_item"] == tpl_rows[0]["checklist_item"] and nxt["issue_number"] == "5799")
    check("next done is None", ni.next_item_from_text(done_text) is None)
    check("next render", ni.render_next(nxt) == "R-01 (%s) %s [missing]\n" % (tpl_rows[0]["category"], tpl_rows[0]["checklist_item"]))
    check("next render None empty", ni.render_next(None) == "")
    try:
        check("next JSON parses", json.loads(ni.render_next(nxt, True))["repro_id"] == "R-01")
    except Exception:
        check("next JSON parses", False)
    env_next = ni.next_item_from_text(tpl_text, "environment")
    check("next category case-insensitive", env_next is not None and env_next["category"] == "Environment")
    check("next bad status skipped", ni.next_item_from_text(buf2.getvalue())["repro_id"] == "R-01")
    check("next bad status unknown 1", [r["repro_id"] for r in ni.unknown_rows_from_text(buf2.getvalue())] == ["R-03"])
    try:
        ni.next_item_from_text(tpl_text, "No such category")
        check("next unknown category raises", False)
    except ValueError:
        check("next unknown category raises", True)
    with tempfile.TemporaryDirectory() as d:
        tpl_path5 = os.path.join(d, "filled.csv"); open(tpl_path5, "w", encoding="utf-8", newline="").write(tpl_text)
        out_n = os.path.join(d, "next.txt")
        proc25 = subprocess.run([sys.executable, os.path.join(ROOT, "next_item.py"), tpl_path5, "-o", out_n], capture_output=True, text=True)
        check("next CLI exits 0 writes file", proc25.returncode == 0 and os.path.exists(out_n) and open(out_n, encoding="utf-8").read() == ni.render_next(nxt))
        check("next CLI stdout matches", proc25.stdout == ni.render_next(nxt))
        proc26 = subprocess.run([sys.executable, os.path.join(ROOT, "next_item.py")], capture_output=True, text=True)
        check("next CLI no args exits 0", proc26.returncode == 0 and proc26.stdout.startswith("R-01 ("))
        proc27 = subprocess.run([sys.executable, os.path.join(ROOT, "next_item.py"), tpl_path5, "--json"], capture_output=True, text=True)
        try:
            check("next CLI JSON", proc27.returncode == 0 and json.loads(proc27.stdout)["repro_id"] == "R-01")
        except Exception:
            check("next CLI JSON", False)
        proc28 = subprocess.run([sys.executable, os.path.join(ROOT, "next_item.py"), os.path.join(ROOT, "nope.csv")], capture_output=True, text=True)
        check("next CLI missing exits 2", proc28.returncode == 2)
        bad6 = os.path.join(d, "bad6.csv"); open(bad6, "w", encoding="utf-8").write("a,b\n1,2\n")
        proc29 = subprocess.run([sys.executable, os.path.join(ROOT, "next_item.py"), bad6], capture_output=True, text=True)
        check("next CLI bad columns exits 2", proc29.returncode == 2)
        proc30 = subprocess.run([sys.executable, os.path.join(ROOT, "next_item.py"), tpl_path5, "--category", "Nope"], capture_output=True, text=True)
        check("next CLI bad category exits 2", proc30.returncode == 2)
    check("CSV unchanged by next", digest(CSV_PATH) == before)
    print("NOTE Hugging Face publish and live browser rendering untested; no live URL claimed")
    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
