#!/usr/bin/env python3
"""Offline manifest audit for herdr-5799-dataset publish verification.
No network, no upload, no token code.
Checks manifest.json target, SHA-256 of dataset.csv/README.md, and
counts (15 checklist steps 1-15, >=1 FACT row referencing 5799).
Also validates the CSV header contains the required columns
(row_type, step, claim_label, source_url); a missing column or an
empty file is a validation failure, not a silent zero count.
New: --dataset-dir verifies a dataset folder has a non-empty
README.md and a data/ folder with at least one non-empty CSV whose
rows parse with the required columns.
Usage:
  python3 manifest_audit.py --manifest manifest.json --csv dataset.csv --readme README.md [--tsv audit.tsv] [--dataset-dir DATASET_DIR]
Exit: 0 PASS, 1 validation/count/target/dataset-dir mismatch, 2 missing/unreadable, 3 SHA-256 drift.
"""
import argparse, csv, hashlib, json, sys
from pathlib import Path

TARGET_REPO = "hivepunk-864-6951a40d/herdr-5799-dataset"
TARGET_URL = "https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset"
REQUIRED_COLUMNS = ("row_type", "step", "claim_label", "source_url")

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def count_rows(csv_path):
    checklist, facts, fact5799 = [], 0, 0
    with Path(csv_path).open(newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        raw_names = [(k or "").strip().lstrip("\ufeff").lower() for k in (r.fieldnames or [])]
        if not r.fieldnames or not any(raw_names):
            raise ValueError("csv has no header row")
        missing_cols = [c for c in REQUIRED_COLUMNS if c not in raw_names]
        if missing_cols:
            raise ValueError(f"csv missing required columns: {missing_cols!r}")
        norm = {(k or "").strip().lstrip("\ufeff").lower(): k for k in (r.fieldnames or [])}
        def get(row, name):
            return (row.get(norm.get(name, name)) or "").strip()
        for row in r:
            rt = get(row, "row_type").lower()
            label = get(row, "claim_label").upper()
            src = get(row, "source_url")
            if rt == "checklist":
                checklist.append(get(row, "step"))
            elif rt == "fact":
                facts += 1
                if label == "FACT" and "5799" in src:
                    fact5799 += 1
    return {"checklist_rows": len(checklist), "fact_rows": facts, "fact_rows_5799": fact5799}, checklist

def check_dataset_dir(dataset_dir):
    """Return list of errors for a dataset folder (empty = ok). Caller handles missing dir as exit 2."""
    errors = []
    base = Path(dataset_dir)
    readme = base / "README.md"
    if not readme.is_file():
        errors.append(f"dataset README.md missing: {readme}")
    elif not readme.read_text(encoding="utf-8", errors="strict").strip():
        errors.append(f"dataset README.md empty: {readme}")
    data = base / "data"
    if not data.is_dir():
        errors.append(f"dataset data/ missing: {data}")
        return errors
    csvs = sorted(data.glob("*.csv"))
    if not csvs:
        errors.append(f"dataset data/ has no CSV: {data}")
        return errors
    for csv_path in csvs:
        try:
            text = csv_path.read_text(encoding="utf-8-sig")
            if not text.strip():
                errors.append(f"dataset data CSV empty: {csv_path}")
                continue
            count_rows(csv_path)
        except Exception as e:
            errors.append(f"dataset data CSV unreadable: {csv_path}: {e}")
    return errors

def audit(manifest, csv_path, readme_path):
    errors, drift, rows_out = [], [], []
    if manifest.get("target_repo") != TARGET_REPO:
        errors.append(f"target_repo mismatch: {manifest.get('target_repo')!r}")
    if manifest.get("target_url") != TARGET_URL:
        errors.append(f"target_url mismatch: {manifest.get('target_url')!r}")
    by_role = {f.get("role"): f for f in manifest.get("files", []) if isinstance(f, dict)}
    for role, path in (("data", Path(csv_path)), ("readme", Path(readme_path))):
        entry = by_role.get(role)
        if entry is None:
            errors.append(f"manifest missing {role} file")
            rows_out.append((role, str(path), "missing-manifest-entry"))
        elif not path.is_file():
            errors.append(f"{role} file missing: {path}")
            rows_out.append((role, str(path), "missing"))
        else:
            actual = sha256(path)
            ok = actual == entry.get("sha256")
            rows_out.append((role, str(path), actual))
            if not ok:
                drift.append(f"{role} sha256 drift: manifest={entry.get('sha256')} actual={actual}")
    counts = None
    if Path(csv_path).is_file():
        try:
            counts, steps = count_rows(csv_path)
            if steps != [str(n) for n in range(1, 16)]:
                errors.append(f"checklist steps not 1-15 in order: {steps!r}")
            if counts["fact_rows_5799"] == 0:
                errors.append("no FACT row referencing 5799")
            exp = manifest.get("counts")
            if isinstance(exp, dict):
                for k, v in counts.items():
                    if exp.get(k) != v:
                        errors.append(f"count mismatch {k}: manifest={exp.get(k)} actual={v}")
        except Exception as e:
            errors.append(f"csv unreadable: {e}")
    return errors, drift, rows_out, counts

def main(argv=None):
    p = argparse.ArgumentParser(description="Offline manifest audit (no network)")
    p.add_argument("--manifest", default="manifest.json")
    p.add_argument("--csv", default="dataset.csv")
    p.add_argument("--readme", default="README.md")
    p.add_argument("--tsv", default=None, help="optional TSV audit output path")
    p.add_argument("--dataset-dir", default=None, help="optional dataset folder with README.md and data/*.csv")
    a = p.parse_args(argv)
    mp = Path(a.manifest)
    if not mp.is_file():
        print(f"FAIL missing: missing manifest: {mp}")
        return 2
    try:
        manifest = json.loads(mp.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"FAIL missing: unreadable manifest: {e}")
        return 2
    for label, path in (("csv", a.csv), ("readme", a.readme)):
        if not Path(path).is_file():
            print(f"FAIL missing: missing {label}: {path}")
            return 2
    if a.dataset_dir is not None:
        if not Path(a.dataset_dir).is_dir():
            print(f"FAIL missing: missing dataset-dir: {a.dataset_dir}")
            return 2
        ds_errors = check_dataset_dir(a.dataset_dir)
        if ds_errors:
            print(f"FAIL validation: {'; '.join(ds_errors)}")
            return 1
    errors, drift, rows_out, counts = audit(manifest, a.csv, a.readme)
    if a.tsv:
        lines = ["role\tpath\tsha256"] + [f"{r}\t{p}\t{s}" for r, p, s in rows_out]
        Path(a.tsv).write_text("\n".join(lines) + "\n", encoding="utf-8")
    if drift:
        print(f"FAIL drift: {'; '.join(drift)}")
        return 3
    if errors:
        print(f"FAIL validation: {'; '.join(errors)}")
        return 1
    extra = f" dataset_dir={a.dataset_dir}" if a.dataset_dir else ""
    print(f"PASS audit -> {mp} target={TARGET_URL} counts={counts}{extra}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
