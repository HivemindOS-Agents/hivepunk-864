#!/usr/bin/env python3
"""Offline self-test for publish_check. Temp fixtures only, no network."""
import csv, hashlib, json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish_check as pc

FAIL = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)

SRC5799 = "https://github.com/herdr-dev/herdr/issues/5799"

def write_csv(path, steps, facts, label="DERIVED", url="https://example.org/item"):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["row_type", "step", "claim_label", "source_url", "claim"])
        w.writeheader()
        for s in steps:
            w.writerow({"row_type": "checklist", "step": str(s), "claim_label": label, "source_url": url, "claim": "step"})
        for lab, src in facts:
            w.writerow({"row_type": "fact", "step": "", "claim_label": lab, "source_url": src, "claim": "fact"})

def main():
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        csvp, rdp, out = d / "dataset.csv", d / "README.md", d / "manifest.json"
        rdp.write_text("# herdr-5799 dataset\n", encoding="utf-8")
        write_csv(csvp, list(range(1, 16)), [("FACT", SRC5799)])
        rc = pc.main(["--csv", str(csvp), "--readme", str(rdp), "--out", str(out)])
        check("valid bundle exit0 and manifest written", rc == 0 and out.is_file())
        m = json.loads(out.read_text(encoding="utf-8"))
        check("manifest target repo", m["target_repo"] == "hivepunk-864-6951a40d/herdr-5799-dataset")
        check("manifest target url", m["target_url"] == pc.TARGET_URL)
        check("manifest counts", m["counts"] == {"checklist_rows": 15, "fact_rows": 1, "fact_rows_5799": 1})
        check("data sha256", m["files"][0]["sha256"] == hashlib.sha256(csvp.read_bytes()).hexdigest())
        check("readme sha256", m["files"][1]["sha256"] == hashlib.sha256(rdp.read_bytes()).hexdigest())
        check("verify clean exit0", pc.main(["--verify", str(out), "--csv", str(csvp), "--readme", str(rdp)]) == 0)
        # drift
        rdp.write_text("# changed\n", encoding="utf-8")
        check("verify drift exit3", pc.main(["--verify", str(out), "--csv", str(csvp), "--readme", str(rdp)]) == 3)
        rdp.write_text("# herdr-5799 dataset\n", encoding="utf-8")
        # invalid label
        write_csv(csvp, list(range(1, 16)), [("FACT", SRC5799)], label="GUESS")
        check("bad label exit1", pc.main(["--csv", str(csvp), "--readme", str(rdp), "--out", str(out)]) == 1)
        # non-http source
        write_csv(csvp, list(range(1, 16)), [("FACT", SRC5799)], url="ftp://example.org/x")
        check("non-http source exit1", pc.main(["--csv", str(csvp), "--readme", str(rdp), "--out", str(out)]) == 1)
        # wrong steps (14 only)
        write_csv(csvp, list(range(1, 15)), [("FACT", SRC5799)])
        check("14 checklist rows exit1", pc.main(["--csv", str(csvp), "--readme", str(rdp), "--out", str(out)]) == 1)
        # steps out of order
        write_csv(csvp, [2, 1] + list(range(3, 16)), [("FACT", SRC5799)])
        check("out-of-order steps exit1", pc.main(["--csv", str(csvp), "--readme", str(rdp), "--out", str(out)]) == 1)
        # fact row not referencing 5799
        write_csv(csvp, list(range(1, 16)), [("FACT", "https://example.org/other")])
        check("no 5799 FACT exit1", pc.main(["--csv", str(csvp), "--readme", str(rdp), "--out", str(out)]) == 1)
        # 5799 present but not FACT label
        write_csv(csvp, list(range(1, 16)), [("DERIVED", SRC5799)])
        check("5799 non-FACT exit1", pc.main(["--csv", str(csvp), "--readme", str(rdp), "--out", str(out)]) == 1)
        # empty readme
        write_csv(csvp, list(range(1, 16)), [("FACT", SRC5799)])
        rdp.write_text("", encoding="utf-8")
        check("empty readme exit1", pc.main(["--csv", str(csvp), "--readme", str(rdp), "--out", str(out)]) == 1)
        rdp.write_text("# herdr-5799 dataset\n", encoding="utf-8")
        # missing files
        check("missing csv exit2", pc.main(["--csv", str(d / "nope.csv"), "--readme", str(rdp), "--out", str(out)]) == 2)
        check("missing readme exit2", pc.main(["--csv", str(csvp), "--readme", str(d / "nope.md"), "--out", str(out)]) == 2)
        check("missing manifest verify exit2", pc.main(["--verify", str(d / "nope.json"), "--csv", str(csvp), "--readme", str(rdp)]) == 2)
    print(f"--- {len(FAIL)} failure(s) ---")
    print("NOTE fixtures only; no network call, upload, token use, and nothing published")
    print("NOTE live HF URL and upstream herdr 5799 contents not confirmed here (untested)")
    return 1 if FAIL else 0

if __name__ == "__main__":
    sys.exit(main())
