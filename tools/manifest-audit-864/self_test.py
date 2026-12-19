#!/usr/bin/env python3
"""Offline self-test for manifest_audit. Temp fixtures only, no network."""
import csv, hashlib, json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import manifest_audit as ma

FAIL = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def write_csv(path):
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["row_type", "step", "claim_label", "source_url", "claim"])
        w.writeheader()
        for s in range(1, 16):
            w.writerow({"row_type": "checklist", "step": str(s), "claim_label": "DERIVED", "source_url": "https://example.org/item", "claim": "step"})
        w.writerow({"row_type": "fact", "step": "", "claim_label": "FACT", "source_url": "https://github.com/herdr-dev/herdr/issues/5799", "claim": "fact"})

def manifest_for(csvp, rdp, counts=None, repo=ma.TARGET_REPO, url=ma.TARGET_URL):
    return {"target_repo": repo, "target_url": url, "counts": counts or {"checklist_rows": 15, "fact_rows": 1, "fact_rows_5799": 1}, "files": [{"role": "data", "name": "dataset.csv", "sha256": sha(csvp)}, {"role": "readme", "name": "README.md", "sha256": sha(rdp)}]}

def main():
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        csvp, rdp, mp, tsv = d / "dataset.csv", d / "README.md", d / "manifest.json", d / "audit.tsv"
        rdp.write_text("# herdr-5799 dataset\n", encoding="utf-8")
        write_csv(csvp)
        mp.write_text(json.dumps(manifest_for(csvp, rdp)), encoding="utf-8")
        check("good audit exit0", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp), "--tsv", str(tsv)]) == 0)
        check("tsv written with hashes", tsv.is_file() and sha(csvp) in tsv.read_text(encoding="utf-8") and "role" in tsv.read_text(encoding="utf-8"))
        counts, steps = ma.count_rows(csvp)
        check("count_rows 15/1/1", counts == {"checklist_rows": 15, "fact_rows": 1, "fact_rows_5799": 1} and steps == [str(n) for n in range(1, 16)])
        # New: dataset-dir good/bad
        ds = d / "ds"
        (ds / "data").mkdir(parents=True)
        (ds / "README.md").write_text("# card\n", encoding="utf-8")
        write_csv(ds / "data" / "dataset.csv")
        mp.write_text(json.dumps(manifest_for(csvp, rdp)), encoding="utf-8")
        check("dataset-dir good exit0", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp), "--dataset-dir", str(ds)]) == 0)
        check("check_dataset_dir good empty", ma.check_dataset_dir(ds) == [])
        (ds / "README.md").write_text("", encoding="utf-8")
        check("dataset-dir empty README exit1", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp), "--dataset-dir", str(ds)]) == 1)
        (ds / "README.md").write_text("# card\n", encoding="utf-8")
        (ds / "data" / "dataset.csv").unlink()
        check("dataset-dir no data CSV exit1", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp), "--dataset-dir", str(ds)]) == 1)
        check("dataset-dir missing exit2", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp), "--dataset-dir", str(d / "nope")]) == 2)
        rdp.write_text("# changed\n", encoding="utf-8")
        check("drift exit3", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp)]) == 3)
        rdp.write_text("# herdr-5799 dataset\n", encoding="utf-8")
        mp.write_text(json.dumps(manifest_for(csvp, rdp, repo="example/other")), encoding="utf-8")
        check("wrong target exit1", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp)]) == 1)
        mp.write_text(json.dumps(manifest_for(csvp, rdp, counts={"checklist_rows": 14, "fact_rows": 1, "fact_rows_5799": 1})), encoding="utf-8")
        check("count mismatch exit1", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp)]) == 1)
        mp.write_text(json.dumps(manifest_for(csvp, rdp)), encoding="utf-8")
        check("missing csv exit2", ma.main(["--manifest", str(mp), "--csv", str(d / "nope.csv"), "--readme", str(rdp)]) == 2)
        check("missing readme exit2", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(d / "nope.md")]) == 2)
        check("missing manifest exit2", ma.main(["--manifest", str(d / "nope.json"), "--csv", str(csvp), "--readme", str(rdp)]) == 2)
        bad = d / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        check("unreadable manifest exit2", ma.main(["--manifest", str(bad), "--csv", str(csvp), "--readme", str(rdp)]) == 2)
        with csvp.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["row_type", "step", "claim_label", "source_url"])
            w.writeheader()
            for s in range(1, 16):
                w.writerow({"row_type": "checklist", "step": str(s), "claim_label": "DERIVED", "source_url": "https://example.org/item"})
            w.writerow({"row_type": "fact", "step": "", "claim_label": "FACT", "source_url": "https://example.org/other"})
        mp.write_text(json.dumps(manifest_for(csvp, rdp, counts={"checklist_rows": 15, "fact_rows": 1, "fact_rows_5799": 0})), encoding="utf-8")
        check("no 5799 FACT exit1", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp)]) == 1)
        with csvp.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["row_type", "step", "claim_label"])
            w.writeheader()
            w.writerow({"row_type": "checklist", "step": "1", "claim_label": "DERIVED"})
        mp.write_text(json.dumps(manifest_for(csvp, rdp)), encoding="utf-8")
        check("missing column exit1", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp)]) == 1)
        csvp.write_text("", encoding="utf-8")
        mp.write_text(json.dumps(manifest_for(csvp, rdp)), encoding="utf-8")
        check("empty csv exit1", ma.main(["--manifest", str(mp), "--csv", str(csvp), "--readme", str(rdp)]) == 1)
    print(f"--- {len(FAIL)} failure(s) ---")
    print("NOTE fixtures only; no network call, upload, token use, and nothing published")
    print("NOTE live HF URL and upstream herdr 5799 contents not confirmed here (untested/unverified)")
    return 1 if FAIL else 0

if __name__ == "__main__":
    sys.exit(main())
