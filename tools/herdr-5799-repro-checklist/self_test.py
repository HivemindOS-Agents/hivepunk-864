#!/usr/bin/env python3
"""Offline self-test for publish_prep.py + make_publish_bundle.py + publish_record.py. No network, nothing published."""
import csv, hashlib, io, json, shutil, sys, tempfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import publish_prep
import make_publish_bundle
import publish_record
FAIL = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: FAIL.append(name)
def run(argv, fn=None):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try: code = (fn or publish_prep.main)(argv)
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
def stage_copy(td, name):
    dst = td / name
    shutil.copytree(td / "stage", dst)
    return dst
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
        code, out, _ = run(["--verify", str(staging), "--json"])
        vres = json.loads(out) if out.strip() else {}
        check("verify good staging exit0", code == 0 and vres.get("ok") is True and vres.get("counts", {}).get("checklist_rows") == 15 and vres.get("counts", {}).get("fact_rows_5799") == 1)
        mut = stage_copy(td, "mut_csv")
        mb = (mut / "dataset.csv").read_bytes().replace(b"Record herdr version", b"Record Xerdr version", 1)
        (mut / "dataset.csv").write_bytes(mb)
        code, out, _ = run(["--verify", str(mut), "--json"])
        vres = json.loads(out) if out.strip() else {}
        check("verify mutated CSV exit1", code == 1 and vres.get("ok") is False and any("dataset.csv" in e for e in vres.get("errors", [])))
        mut2 = stage_copy(td, "mut_manifest_count")
        m2 = json.loads((mut2 / "manifest.json").read_text(encoding="utf-8")); m2["counts"]["total_rows"] = 999
        (mut2 / "manifest.json").write_text(json.dumps(m2, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        code, out, _ = run(["--verify", str(mut2), "--json"])
        vres = json.loads(out) if out.strip() else {}
        check("verify mutated manifest count exit1", code == 1 and vres.get("ok") is False and any("counts" in e for e in vres.get("errors", [])))
        mut3 = stage_copy(td, "mut_manifest_sha")
        m3 = json.loads((mut3 / "manifest.json").read_text(encoding="utf-8")); m3["sha256"]["dataset.csv"] = "0" * 64
        (mut3 / "manifest.json").write_text(json.dumps(m3, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        code, out, _ = run(["--verify", str(mut3), "--json"])
        vres = json.loads(out) if out.strip() else {}
        check("verify mutated manifest sha exit1", code == 1 and vres.get("ok") is False and any("sha256" in e for e in vres.get("errors", [])))
        mut4 = stage_copy(td, "mut_readme")
        (mut4 / "README.md").write_text("# wrong card\n", encoding="utf-8")
        code, out, _ = run(["--verify", str(mut4), "--json"])
        vres = json.loads(out) if out.strip() else {}
        check("verify mutated README exit1", code == 1 and vres.get("ok") is False and any(("README" in e or "target" in e) for e in vres.get("errors", [])))
        mut5 = stage_copy(td, "missing_readme"); (mut5 / "README.md").unlink()
        code, out, _ = run(["--verify", str(mut5), "--json"])
        check("verify missing README exit2", code == 2)
        code, _, _ = run(["--verify", str(td / "nope"), "--json"])
        check("verify missing folder exit2", code == 2)
        code, _, _ = run(["--verify", str(staging), "--check-only", "--json"])
        check("verify+check-only exit2", code == 2)
        before = hashlib.sha256((staging / "dataset.csv").read_bytes()).hexdigest()
        code, _, _ = run(["--verify", str(staging), "--json"])
        after = hashlib.sha256((staging / "dataset.csv").read_bytes()).hexdigest()
        check("verify is read-only", code == 0 and before == after)
        # --- make_publish_bundle ---
        bundle = td / "bundle"
        code, out, _ = run(["--bundle", str(bundle), "--json"], make_publish_bundle.main)
        bres = json.loads(out) if out.strip() else {}
        check("bundle exit0 ok", code == 0 and bres.get("ok") is True and bres.get("verify_ok") is True)
        check("bundle target+url", bres.get("target_repo") == "hivepunk-864-6951a40d/herdr-5799-dataset" and bres.get("dataset_url") == "https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset")
        check("bundle counts", bres.get("counts") == {"total_rows": 17, "checklist_rows": 15, "fact_rows": 2, "fact_rows_5799": 1})
        check("bundle files present", all((bundle / n).is_file() for n in ["dataset.csv", "README.md", "manifest.json", "publish_handoff.md"]))
        check("bundle CSV unchanged", (bundle / "dataset.csv").read_bytes() == publish_prep.DATASET_CSV.encode("utf-8"))
        handoff = (bundle / "publish_handoff.md").read_text(encoding="utf-8")
        check("handoff names target+counts+hash", "hivepunk-864-6951a40d/herdr-5799-dataset" in handoff and "checklist_rows: 15" in handoff and hashlib.sha256((bundle / "dataset.csv").read_bytes()).hexdigest() in handoff)
        check("handoff no upload instructions", "huggingface-cli" not in handoff and "HfApi" not in handoff and "hf upload" not in handoff.lower())
        code, out, _ = run(["--verify", str(bundle), "--json"])
        check("bundle passes verify", code == 0 and json.loads(out).get("ok") is True)
        code, _, _ = run(["--bundle", str(bundle), "--json"], make_publish_bundle.main)
        check("bundle refuses non-empty exit2", code == 2)
        code, out, _ = run(["--bundle", str(td / "b2"), "--csv", str(td / "nope.csv"), "--json"], make_publish_bundle.main)
        check("bundle missing csv exit2", code == 2 and not (td / "b2").exists())
        # --- publish_record ---
        record_dir = td / "record"
        code, out, _ = run(["--bundle", str(bundle), "--record", str(record_dir), "--json"], publish_record.main)
        rres = json.loads(out) if out.strip() else {}
        check("record exit0 ready not published", code == 0 and rres.get("ok") is True and rres.get("ready_for_publish") is True and rres.get("published") is False)
        check("record target+url", rres.get("target_repo") == "hivepunk-864-6951a40d/herdr-5799-dataset" and rres.get("dataset_url") == "https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset")
        check("record counts+hash", rres.get("counts", {}).get("checklist_rows") == 15 and rres.get("counts", {}).get("fact_rows_5799") == 1 and rres.get("sha256", {}).get("dataset.csv") == hashlib.sha256((bundle / "dataset.csv").read_bytes()).hexdigest())
        check("record files present", all((record_dir / n).is_file() for n in ["publish_record.json", "PUBLISH_READY.md"]))
        saved = json.loads((record_dir / "publish_record.json").read_text(encoding="utf-8"))
        check("record json saved matches", saved.get("dataset_url") == rres.get("dataset_url") and saved.get("published") is False)
        ready = (record_dir / "PUBLISH_READY.md").read_text(encoding="utf-8")
        check("ready md states not published", "not been published" in ready and "hivepunk-864-6951a40d/herdr-5799-dataset" in ready)
        code, _, _ = run(["--bundle", str(bundle), "--record", str(record_dir), "--json"], publish_record.main)
        check("record refuses non-empty exit2", code == 2)
        code, out, _ = run(["--bundle", str(mut), "--record", str(td / "record2"), "--json"], publish_record.main)
        check("record drifted bundle exit1 no record", code == 1 and not (td / "record2").exists())
        code, out, _ = run(["--bundle", str(td / "nope"), "--record", str(td / "record3"), "--json"], publish_record.main)
        check("record missing bundle exit2", code == 2 and not (td / "record3").exists())
    print("NOTE fixtures only; no network call, upload, token use, and nothing published")
    print("NOTE upstream herdr claims not re-verified here (untested); HF rendering untested")
    print(f"--- {len(FAIL)} failure(s) ---")
    return 1 if FAIL else 0
if __name__ == "__main__":
    sys.exit(main())
