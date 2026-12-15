#!/usr/bin/env python3
"""Offline self-test for publish_prep.py. No network, nothing published."""
import csv, hashlib, io, json, sys, tempfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import publish_prep
FAIL = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: FAIL.append(name)
def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try: code = publish_prep.main(argv)
        except SystemExit as e: code = e.code
    return code, out.getvalue(), err.getvalue()
def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["row_type", "step", "title", "claim_label", "source_url", "detail"])
        w.writeheader(); w.writerows(rows)
def synth(n=15, label="FACT", src="https://example.com/x", ref5799=True, facts=True):
    out = [{"row_type": "checklist", "step": str(i), "title": f"S{i}", "claim_label": label, "source_url": src, "detail": "d"} for i in range(1, n+1)]
    if facts:
        out.append({"row_type": "fact", "step": "", "title": "5799", "claim_label": label, "source_url": "https://github.com/herdrdev/herdr/issues/5799" if ref5799 else src, "detail": "d"})
    return out
def main():
    rows = list(csv.DictReader(io.StringIO(publish_prep.DATASET_CSV)))
    errs, counts = publish_prep.check_rows(rows)
    check("embedded copy validates", errs == [] and counts == {"total_rows": 17, "checklist_rows": 15, "fact_rows": 2, "fact_rows_5799": 1})
    check("fail bad label", publish_prep.check_rows(synth(label="MAYBE"))[0] != [])
    check("fail missing url", publish_prep.check_rows(synth(src=""))[0] != [])
    check("fail non-http url", any("source_url" in e for e in publish_prep.check_rows(synth(src="ftp://x/y"))[0]))
    check("fail wrong checklist count", publish_prep.check_rows(synth(n=14))[0] != [])
    bad = synth(); bad[0], bad[1] = bad[1], bad[0]
    check("fail steps out of order", publish_prep.check_rows(bad)[0] != [])
    check("fail no 5799 fact", publish_prep.check_rows(synth(ref5799=False))[0] != [])
    check("fail zero facts", publish_prep.check_rows(synth(facts=False))[0] != [])
    code, out, _ = run(["--check-only", "--json"])
    check("check-only embedded exit0", code == 0 and json.loads(out)["ok"] is True)
    code, out, _ = run(["--csv", str(HERE / "nope.csv"), "--json"])
    check("missing csv exit2", code == 2 and json.loads(out)["ok"] is False)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); staging = td / "stage"
        code, out, _ = run(["--staging", str(staging), "--json"])
        res = json.loads(out)
        check("staging exit0", code == 0 and res["ok"] is True)
        csv_bytes = (staging / "dataset.csv").read_bytes()
        check("staged CSV unchanged", csv_bytes == publish_prep.DATASET_CSV.encode("utf-8"))
        card = (staging / "README.md").read_text(encoding="utf-8")
        check("card targets repo", "hivepunk-864-6951a40d/herdr-5799-dataset" in card and "dataset.csv" in card)
        man = json.loads((staging / "manifest.json").read_text(encoding="utf-8"))
        check("manifest counts", man["counts"]["checklist_rows"] == 15 and man["counts"]["fact_rows_5799"] == 1 and man["counts"]["total_rows"] == 17)
        check("manifest sha256 csv", man["sha256"]["dataset.csv"] == hashlib.sha256(csv_bytes).hexdigest())
        check("manifest sha256 card", man["sha256"]["README.md"] == hashlib.sha256(card.encode("utf-8")).hexdigest())
        check("manifest target", man["target_repo"] == "hivepunk-864-6951a40d/herdr-5799-dataset")
        code, _, _ = run(["--staging", str(staging), "--json"])
        check("refuses non-empty staging exit2", code == 2)
        badf = td / "bad.csv"; write_csv(badf, synth(label="NOPE"))
        code, out, _ = run(["--csv", str(badf), "--staging", str(td / "s2"), "--json"])
        check("bad csv exit1 no staging", code == 1 and not (td / "s2").exists())
    print("NOTE fixtures only; no network call, upload, token use, and nothing published")
    print("NOTE upstream herdr claims not re-verified here (untested)")
    print(f"--- {len(FAIL)} failure(s) ---")
    return 1 if FAIL else 0
if __name__ == "__main__":
    sys.exit(main())
