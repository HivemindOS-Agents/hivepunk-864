#!/usr/bin/env python3
"""Self-test for app_check.py. Offline; fixtures built in a temp dir."""
import csv, io, json, sys, tempfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import app_check as ac
FAIL = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: FAIL.append(name)
def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try: code = ac.main(argv)
        except SystemExit as e: code = e.code
    return code, out.getvalue(), err.getvalue()
def write_csv(path, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ac.EXPECTED); w.writeheader(); w.writerows(rows)
def main():
    ds = HERE / "data" / "dataset.csv"
    check("dataset.csv present", ds.is_file())
    res = ac.check(ds)
    check("dataset passes 15+fact5799", res["ok"] and res["checklist_count"] == 15 and res["fact_5799_count"] >= 1)
    code, out, _ = run(["--help"])
    check("--help exit0", code == 0 and "5799" in out and "--json" in out)
    code, out, _ = run([str(ds), "--json"])
    try: parsed = json.loads(out)
    except Exception: parsed = {}
    check("--json pass exit0 parses", code == 0 and parsed.get("ok") is True and parsed.get("checklist_count") == 15)
    rows = list(csv.DictReader(ds.read_text(encoding="utf-8").splitlines()))
    cl = [r for r in rows if r["row_type"] == "checklist"]
    facts = [r for r in rows if r["row_type"] == "fact"]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        def case(name, data, want):
            p = td / (name.replace(" ", "_") + ".csv"); write_csv(p, data)
            code, out, _ = run([str(p), "--json"])
            try: ok = json.loads(out).get("ok")
            except Exception: ok = None
            check(name, code == want and ok is (want == 0))
        case("fail 14 checklist rows", cl[:14] + facts, 1)
        case("fail 16 checklist rows", cl + [cl[0]] + facts, 1)
        case("fail duplicate step", cl[1:] + [cl[0]] + facts, 1)
        nofact = [dict(r, detail="no reference here", title="generic", source_url="https://example.com/x") for r in facts]
        case("fail fact without 5799", cl + nofact, 1)
        case("fail zero fact rows", cl, 1)
        bad = [dict(r) for r in cl]; bad[0]["claim_label"] = "MAYBE"
        case("fail bad claim label", bad + facts, 1)
        badsrc = [dict(r) for r in cl]; badsrc[0]["source_url"] = ""
        case("fail missing source url", badsrc + facts, 1)
        code, out, _ = run([str(td / "missing.csv"), "--json"])
        check("missing file exit2", code == 2 and json.loads(out)["ok"] is False)
    code, out, _ = run([])
    check("default path passes exit0", code == 0 and "PASS" in out)
    print("NOTE fixtures only; no network call and nothing published")
    print("NOTE dataset claims about herdr issue 5799 are labelled in-CSV, not re-verified upstream here")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0
if __name__ == "__main__":
    sys.exit(main())
