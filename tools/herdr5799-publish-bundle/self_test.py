#!/usr/bin/env python3
"""Offline self-test for publish_bundle. Temp fixtures only, no network."""
import csv, hashlib, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish_bundle as pb

FAIL = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: FAIL.append(name)

def write_csv(path, checklist_steps, fact_srcs):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["row_type","step","claim_label","source_url","claim"])
        w.writeheader()
        for s in checklist_steps:
            w.writerow({"row_type":"checklist","step":str(s),"claim_label":"DERIVED","source_url":"https://example.org/item","claim":"step"})
        for src in fact_srcs:
            w.writerow({"row_type":"fact","step":"","claim_label":"FACT","source_url":src,"claim":"fact"})

def main():
    src5799 = "https://github.com/herdr-dev/herdr/issues/5799"
    with tempfile.TemporaryDirectory() as td:
        d = Path(td); csvp = d/"dataset.csv"; rdp = d/"README.md"; out = d/"manifest.json"
        rdp.write_text("# herdr-5799 dataset\n", encoding="utf-8")
        write_csv(csvp, list(range(1,16)), [src5799])
        m = pb.build_manifest(csvp, rdp)
        check("target repo", m["target_repo"]=="hivepunk-864-6951a40d/herdr-5799-dataset")
        check("target url", m["target_url"]=="https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset")
        check("counts 15+1+5799", m["counts"]=={"checklist_rows":15,"fact_rows":1,"fact_rows_5799":1})
        check("data hash matches file", m["files"][0]["sha256"]==hashlib.sha256(csvp.read_bytes()).hexdigest())
        check("readme hash matches file", m["files"][1]["sha256"]==hashlib.sha256(rdp.read_bytes()).hexdigest())
        check("verify clean", pb.verify_manifest(m, csvp, rdp)==[])
        check("CLI exit0 writes manifest", pb.main(["--csv",str(csvp),"--readme",str(rdp),"--out",str(out)])==0 and out.is_file())
        # drift detection
        write_csv(csvp, list(range(1,16)), [src5799])
        with csvp.open("a", encoding="utf-8") as f: f.write("")  # touch content below instead
        csvp.write_text(csvp.read_text(encoding="utf-8").replace("step","STEPX",1), encoding="utf-8")
        check("verify detects drift", len(pb.verify_manifest(m, csvp, rdp))==1)
        # validation failures via CLI
        write_csv(csvp, list(range(1,15)), [src5799])
        check("14 checklist rows exit1", pb.main(["--csv",str(csvp),"--readme",str(rdp),"--out",str(out)])==1)
        write_csv(csvp, list(range(1,16)), ["https://example.org/other"])
        check("no 5799 fact exit1", pb.main(["--csv",str(csvp),"--readme",str(rdp),"--out",str(out)])==1)
        write_csv(csvp, list(range(1,16)), [])
        check("zero fact exit1", pb.main(["--csv",str(csvp),"--readme",str(rdp),"--out",str(out)])==1)
        check("missing csv exit2", pb.main(["--csv",str(d/"nope.csv"),"--readme",str(rdp),"--out",str(out)])==2)
    print(f"--- {len(FAIL)} failure(s) ---")
    print("NOTE fixtures only; no network call, upload, token use, and nothing published")
    print("NOTE live HF URL not confirmed here")
    return 1 if FAIL else 0

if __name__=="__main__":
    sys.exit(main())
