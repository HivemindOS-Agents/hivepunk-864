#!/usr/bin/env python3
"""Compact offline self-test for herdr-5799-repro-checklist.

Stdlib only, no network. Imports the tool's own modules and
checks their behaviour on sample data plus the committed CSV.
Exits 0 only when every check passes. UNTESTED until the
HivemindOS runner executes it; no pass is claimed in code.
"""
import csv
import io
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CSV = HERE / "data" / "herdr_5799_repro_checklist.csv"
FAIL = []

def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)

def cli(script, *args):
    return subprocess.run([sys.executable, str(HERE / script), *args],
                          capture_output=True, text=True)

HEADER = "issue_number,repro_id,category,checklist_item,status"
def mk(statuses):
    rows = [HEADER] + ["5799,R-%02d,Environment,item %d,%s" % (i, i, s)
                       for i, s in enumerate(statuses, 1)]
    return "\n".join(rows) + "\n"

def main():
    import diff_checklist, next_item, export_open
    rows = list(csv.DictReader(io.StringIO(CSV.read_text(encoding="utf-8"))))
    check("csv 15 rows", len(rows) == 15)
    check("csv ids R-01..R-15", [r["repro_id"] for r in rows] ==
          ["R-%02d" % i for i in range(1, 16)])
    check("csv all missing", all(r["status"] == "missing" for r in rows))
    check("csv issue 5799", all(r["issue_number"] == "5799" for r in rows))
    tpl = mk(["missing"] * 3); done = mk(["done"] * 3)
    rep = diff_checklist.diff_from_texts(tpl, done)
    check("diff template->done", rep["changed_count"] == 3 and
          rep["newly_complete"] == ["R-01", "R-02", "R-03"] and rep["newly_open"] == [])
    rep = diff_checklist.diff_from_texts(done, tpl)
    check("diff done->template", rep["newly_open"] == ["R-01", "R-02", "R-03"])
    rep = diff_checklist.diff_from_texts(tpl, tpl)
    check("diff identical", rep["changed_count"] == 0 and rep["unknown_count"] == 0)
    bad = mk(["missing", "in-progress", "done"])
    rep = diff_checklist.diff_from_texts(tpl, bad)
    check("diff bad status flagged not counted", rep["unknown_count"] == 1 and
          "R-02" not in rep["newly_complete"] and "R-02" not in rep["newly_open"])
    item = next_item.next_item_from_text(tpl)
    check("next first open", item and item["repro_id"] == "R-01")
    check("next none when done", next_item.next_item_from_text(done) is None)
    check("next bad status skipped", next_item.next_item_from_text(bad)["repro_id"] == "R-01")
    check("export open ids", export_open.render_export(export_open.open_rows_from_text(tpl), "ids") == "R-01\nR-02\nR-03\n")
    check("export open none when done", export_open.open_rows_from_text(done) == [])
    check("export bad not open", len(export_open.open_rows_from_text(bad)) == 1)
    with tempfile.TemporaryDirectory() as tmp:
        b = Path(tmp) / "b.csv"; o = Path(tmp) / "o.csv"
        b.write_text(tpl, encoding="utf-8"); o.write_text(done, encoding="utf-8")
        r = cli("diff_checklist.py", str(b), str(o))
        check("cli diff exit 0", r.returncode == 0 and "Changed: 3" in r.stdout)
        r = cli("diff_checklist.py", str(b), str(Path(tmp) / "no.csv"))
        check("cli diff missing exit 2", r.returncode == 2)
        r = cli("next_item.py", str(b))
        check("cli next exit 0", r.returncode == 0 and "R-01" in r.stdout)
        r = cli("next_item.py", str(Path(tmp) / "no.csv"))
        check("cli next missing exit 2", r.returncode == 2)
        r = cli("export_open.py", str(b), "--format", "tsv")
        check("cli export tsv exit 0", r.returncode == 0 and "R-01" in r.stdout)
    print("NOTE Hugging Face publish and live browser rendering untested; no live URL claimed")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0

if __name__ == "__main__":
    sys.exit(main())
