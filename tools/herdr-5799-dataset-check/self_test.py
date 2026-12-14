#!/usr/bin/env python3
"""Offline self-test for app_check.py. No network, nothing published."""
import csv, io, json, sys, tempfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import app_check
FAIL = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: FAIL.append(name)
def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try: code = app_check.main(argv)
        except SystemExit as e: code = e.code
    return code, out.getvalue(), err.getvalue()
def rows(n_check=15, facts=True, label="FACT", src="https://example.com/x", ref5799=True):
    out = []
    for i in range(1, n_check + 1):
        out.append({"row_type": "checklist", "step": str(i), "title": f"Step {i}", "claim_label": label, "source_url": src, "detail": "d"})
    if facts:
        url = "https://github.com/herdrdev/herdr/issues/5799" if ref5799 else src
        out.append({"row_type": "fact", "step": "", "title": "Herdr issue 5799", "claim_label": label, "source_url": url, "detail": "issue 5799" if ref5799 else "d"})
    return out
def write(path, data):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["row_type", "step", "title", "claim_label", "source_url", "detail"])
        w.writeheader(); w.writerows(data)
def main():
    errs, counts = app_check.check_rows(rows())
    check("synthetic good rows pass", errs == [] and counts == {"checklist_rows": 15, "fact_rows": 1, "fact_rows_5799": 1})
    check("fail zero fact rows", any("zero fact" in e for e in app_check.check_rows(rows(facts=False))[0]))
    check("fail no 5799 fact row", any("5799" in e for e in app_check.check_rows(rows(ref5799=False))[0]))
    check("fail bad claim label", any("claim_label" in e for e in app_check.check_rows(rows(label="MAYBE"))[0]))
    check("fail missing source url", any("source_url" in e for e in app_check.check_rows(rows(src=""))[0]))
    bad = rows(); bad[0], bad[1] = bad[1], bad[0]
    check("fail steps out of order", any("1-15" in e for e in app_check.check_rows(bad)[0]))
    code, out, _ = run(["--csv", str(HERE / "data" / "missing.csv"), "--json"])
    check("missing file exit2", code == 2 and json.loads(out)["ok"] is False)
    code, out, _ = run(["--json"])
    try: res = json.loads(out)
    except Exception: res = {}
    check("default path passes exit0", code == 0 and res.get("ok") is True and res.get("counts", {}).get("checklist_rows") == 15 and res.get("counts", {}).get("fact_rows_5799", 0) >= 1)
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "d.csv"; write(f, rows(facts=False))
        code, out, _ = run(["--csv", str(f), "--json"])
        check("temp zero-fact file exit1", code == 1 and json.loads(out)["ok"] is False)
    print("NOTE fixtures only; no network call and nothing published")
    print("NOTE dataset claims about herdr issue 5799 are labelled in-CSV, not re-verified upstream here")
    print(f"--- {len(FAIL)} failure(s) ---")
    return 1 if FAIL else 0
if __name__ == "__main__":
    sys.exit(main())
