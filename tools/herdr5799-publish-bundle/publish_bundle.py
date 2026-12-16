#!/usr/bin/env python3
"""Prepare an as-is publish bundle manifest for herdr-5799-dataset.
Offline only: no network, no upload, no token/CLI code for any service.
Validates data/dataset.csv (15 checklist rows steps 1-15 + >=1 fact row
referencing 5799), hashes CSV and README, emits a JSON manifest naming
the intended target hivepunk-864-6951a40d/herdr-5799-dataset.
Usage: python3 publish_bundle.py [--csv PATH] [--readme PATH] [--out PATH]
Exit 0 pass, 1 validation failure, 2 missing/unreadable.
"""
import argparse, csv, hashlib, json, re, sys
from pathlib import Path

TARGET_REPO = "hivepunk-864-6951a40d/herdr-5799-dataset"
TARGET_URL = "https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset"
LABELS = {"FACT", "DERIVED", "UNKNOWN"}
URL_RE = re.compile(r"^https?://[^\s]+$")

def _norm(r):
    out = {}
    for k, v in (r or {}).items():
        nk = (k or "").strip().lstrip("\ufeff").strip().lower()
        out[nk] = v
    return out

def check_rows(rows):
    errors, checklist, facts, fact_5799 = [], [], 0, 0
    for i, raw in enumerate(rows, 2):
        r = _norm(raw)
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
            if "5799" in src:
                fact_5799 += 1
        else:
            errors.append(f"row {i}: row_type must be checklist or fact, got {rt!r}")
    expected = [str(n) for n in range(1, 16)]
    if checklist != expected:
        errors.append(f"checklist rows must be exactly steps 1-15 in order, got {checklist!r}")
    if facts == 0:
        errors.append("zero fact rows")
    if fact_5799 == 0:
        errors.append("no fact row referencing herdr issue 5799")
    return errors, {"checklist_rows": len(checklist), "fact_rows": facts, "fact_rows_5799": fact_5799}

def sha256(path):
    h = hashlib.sha256()
    h.update(Path(path).read_bytes())
    return h.hexdigest()

def build_manifest(csv_path, readme_path):
    csv_path, readme_path = Path(csv_path), Path(readme_path)
    if not csv_path.is_file() or not readme_path.is_file():
        raise FileNotFoundError(f"missing {'csv' if not csv_path.is_file() else 'readme'}: {csv_path if not csv_path.is_file() else readme_path}")
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    errors, counts = check_rows(rows)
    if errors:
        raise ValueError("; ".join(errors))
    return {
        "target_repo": TARGET_REPO,
        "target_url": TARGET_URL,
        "as_is": True,
        "counts": counts,
        "files": [
            {"role": "data", "name": "data/dataset.csv", "path": str(csv_path), "sha256": sha256(csv_path)},
            {"role": "readme", "name": "README.md", "path": str(readme_path), "sha256": sha256(readme_path)},
        ],
    }

def verify_manifest(manifest, csv_path, readme_path):
    """Return list of drift errors (empty if hashes still match)."""
    errors = []
    by_role = {f["role"]: f for f in manifest.get("files", [])}
    for role, path in (("data", csv_path), ("readme", readme_path)):
        if role not in by_role:
            errors.append(f"manifest missing {role} file")
        elif not Path(path).is_file():
            errors.append(f"{role} file missing: {path}")
        elif sha256(path) != by_role[role]["sha256"]:
            errors.append(f"{role} file drifted since manifest: {path}")
    if manifest.get("target_repo") != TARGET_REPO:
        errors.append(f"unexpected target_repo {manifest.get('target_repo')!r}")
    return errors

def main(argv=None):
    here = Path(__file__).resolve().parent
    p = argparse.ArgumentParser(description="Build as-is publish manifest (offline, no upload)")
    p.add_argument("--csv", default=str(here / "data" / "dataset.csv"))
    p.add_argument("--readme", default=str(here / "README.md"))
    p.add_argument("--out", default=str(here / "manifest.json"))
    a = p.parse_args(argv)
    try:
        manifest = build_manifest(a.csv, a.readme)
    except FileNotFoundError as e:
        print(f"FAIL missing: {e}")
        return 2
    except ValueError as e:
        print(f"FAIL validation: {e}")
        return 1
    Path(a.out).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"PASS manifest -> {a.out} target={TARGET_URL} counts={manifest['counts']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
