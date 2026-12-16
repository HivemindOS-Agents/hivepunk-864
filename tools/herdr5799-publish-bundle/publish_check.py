#!/usr/bin/env python3
"""Offline publish-readiness checker for herdr-5799-dataset.
No network, no upload, no token code.
Validates a supplied bundle (dataset.csv + README.md):
 - exactly 15 checklist rows, steps 1-15 in order
 - every row claim_label in {FACT, DERIVED, UNKNOWN}
 - every row source_url is http(s)
 - at least one FACT row whose source_url references 5799
 - README.md exists and is non-empty
Computes SHA-256 manifest for hivepunk-864-6951a40d/herdr-5799-dataset.
Usage:
  python3 publish_check.py --csv dataset.csv --readme README.md --out manifest.json
  python3 publish_check.py --verify manifest.json --csv dataset.csv --readme README.md
Exit: 0 PASS, 1 validation FAIL, 2 missing/unreadable, 3 drift on verify.
"""
import argparse, csv, hashlib, json, re, sys
from pathlib import Path

TARGET_REPO = "hivepunk-864-6951a40d/herdr-5799-dataset"
TARGET_URL = "https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset"
LABELS = {"FACT", "DERIVED", "UNKNOWN"}
URL_RE = re.compile(r"^https?://[^\s]+$")
REQUIRED_COLS = ["row_type", "step", "claim_label", "source_url"]

def sha256(path):
    h = hashlib.sha256()
    h.update(Path(path).read_bytes())
    return h.hexdigest()

def _norm_row(raw):
    out = {}
    for k, v in (raw or {}).items():
        nk = (k or "").strip().lstrip("\ufeff").strip().lower()
        out[nk] = v
    return out

def validate_rows(rows, headers):
    errors = []
    lowered = [h.strip().lstrip("\ufeff").lower() for h in headers]
    for col in REQUIRED_COLS:
        if col not in lowered:
            errors.append(f"missing required column: {col}")
    if errors:
        return errors, {"checklist_rows": 0, "fact_rows": 0, "fact_rows_5799": 0}
    checklist, facts, fact_5799 = [], 0, 0
    for i, raw in enumerate(rows, 2):
        r = _norm_row(raw)
        label = (r.get("claim_label") or "").strip().upper()
        src = (r.get("source_url") or "").strip()
        if label not in LABELS:
            errors.append(f"row {i}: claim_label must be FACT/DERIVED/UNKNOWN, got {label!r}")
        if not URL_RE.match(src):
            errors.append(f"row {i}: source_url missing or not http(s): {src!r}")
        rt = (r.get("row_type") or "").strip().lower()
        if rt == "checklist":
            checklist.append((r.get("step") or "").strip())
        elif rt == "fact":
            facts += 1
            # FACT row referencing herdr issue 5799: require FACT label + 5799 in source
            if label == "FACT" and "5799" in src:
                fact_5799 += 1
        else:
            errors.append(f"row {i}: row_type must be checklist or fact, got {rt!r}")
    expected = [str(n) for n in range(1, 16)]
    if checklist != expected:
        errors.append(f"checklist rows must be exactly steps 1-15 in order, got {checklist!r}")
    if facts == 0:
        errors.append("zero fact rows")
    if fact_5799 == 0:
        errors.append("no FACT row referencing herdr issue 5799")
    counts = {"checklist_rows": len(checklist), "fact_rows": facts, "fact_rows_5799": fact_5799}
    return errors, counts

def build_manifest(csv_path, readme_path):
    csv_path, readme_path = Path(csv_path), Path(readme_path)
    if not csv_path.is_file():
        raise FileNotFoundError(f"missing csv: {csv_path}")
    if not readme_path.is_file():
        raise FileNotFoundError(f"missing readme: {readme_path}")
    if not readme_path.read_text(encoding="utf-8", errors="strict").strip():
        raise ValueError("readme: README.md is empty")
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        headers = list(reader.fieldnames or [])
    errors, counts = validate_rows(rows, headers)
    if errors:
        raise ValueError("; ".join(errors))
    return {
        "target_repo": TARGET_REPO,
        "target_url": TARGET_URL,
        "as_is": True,
        "checks": "15 checklist steps 1-15; FACT/DERIVED/UNKNOWN; http(s) sources; >=1 FACT row referencing 5799",
        "counts": counts,
        "files": [
            {"role": "data", "name": "dataset.csv", "path": str(csv_path), "sha256": sha256(csv_path)},
            {"role": "readme", "name": "README.md", "path": str(readme_path), "sha256": sha256(readme_path)},
        ],
    }

def verify_manifest(manifest, csv_path, readme_path):
    errors = []
    if manifest.get("target_repo") != TARGET_REPO:
        errors.append(f"unexpected target_repo {manifest.get('target_repo')!r}")
    if manifest.get("target_url") != TARGET_URL:
        errors.append(f"unexpected target_url {manifest.get('target_url')!r}")
    by_role = {f.get("role"): f for f in manifest.get("files", [])}
    for role, path in (("data", csv_path), ("readme", readme_path)):
        if role not in by_role:
            errors.append(f"manifest missing {role} file")
        elif not Path(path).is_file():
            errors.append(f"{role} file missing: {path}")
        elif sha256(path) != by_role[role].get("sha256"):
            errors.append(f"{role} file drifted since manifest: {path}")
    return errors

def main(argv=None):
    p = argparse.ArgumentParser(description="Offline publish-readiness check (no network/upload)")
    p.add_argument("--csv", default="dataset.csv")
    p.add_argument("--readme", default="README.md")
    p.add_argument("--out", default="manifest.json")
    p.add_argument("--verify", metavar="MANIFEST", default=None, help="verify existing manifest instead of writing one")
    a = p.parse_args(argv)
    if a.verify:
        mpath = Path(a.verify)
        if not mpath.is_file():
            print(f"FAIL missing: missing manifest: {mpath}")
            return 2
        try:
            manifest = json.loads(mpath.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"FAIL missing: unreadable manifest: {e}")
            return 2
        errors = verify_manifest(manifest, a.csv, a.readme)
        if errors:
            print(f"FAIL drift: {'; '.join(errors)}")
            return 3
        print(f"PASS verified {mpath} target={TARGET_URL} counts={manifest.get('counts')}")
        return 0
    try:
        manifest = build_manifest(a.csv, a.readme)
    except FileNotFoundError as e:
        print(f"FAIL missing: {e}")
        return 2
    except (ValueError, UnicodeDecodeError) as e:
        print(f"FAIL validation: {e}")
        return 1
    Path(a.out).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"PASS manifest -> {a.out} target={TARGET_URL} counts={manifest['counts']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
