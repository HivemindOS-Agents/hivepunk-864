#!/usr/bin/env python3
"""Offline checker for data/dataset.csv (herdr issue 5799 dataset).
Stdlib only, no network. Exit 0 pass, 1 validation failure, 2 missing/unreadable.
Usage: python3 app_check.py [--csv PATH] [--json]
"""
import argparse, csv, json, re, sys
from pathlib import Path

LABELS = {"FACT", "DERIVED", "UNKNOWN"}
URL_RE = re.compile(r"^https?://[^\s]+$")

def _norm(r):
    # Normalize column names: strip whitespace/BOM, lower-case. Values handled below.
    out = {}
    for k, v in (r or {}).items():
        nk = (k or "").strip().lstrip("\ufeff").strip().lower()
        out[nk] = v
    return out

def check_rows(rows):
    errors = []
    checklist = []
    facts = 0
    fact_5799 = 0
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

def main(argv=None):
    p = argparse.ArgumentParser(description="Offline-check herdr-5799 dataset.csv")
    here = Path(__file__).resolve().parent
    p.add_argument("--csv", default=str(here / "data" / "dataset.csv"), help="CSV path (default: data/dataset.csv beside this script)")
    p.add_argument("--json", action="store_true", help="Emit JSON verdict")
    a = p.parse_args(argv)
    path = Path(a.csv)
    if not path.is_file():
        res = {"ok": False, "path": str(path), "errors": ["file not found"], "counts": {}}
        print(json.dumps(res, indent=2, sort_keys=True) if a.json else f"FAIL {path}: file not found")
        return 2
    try:
        with path.open(newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    except OSError as e:
        res = {"ok": False, "path": str(path), "errors": [str(e)], "counts": {}}
        print(json.dumps(res, indent=2, sort_keys=True) if a.json else f"FAIL {path}: {e}")
        return 2
    errors, counts = check_rows(rows)
    res = {"ok": not errors, "path": str(path), "counts": counts, "errors": errors}
    if a.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        print(("PASS " if res["ok"] else "FAIL ") + str(path) + f" checklist={counts['checklist_rows']} fact={counts['fact_rows']} fact5799={counts['fact_rows_5799']}")
        for e in errors:
            print("ERROR: " + e)
    return 0 if not errors else 1

if __name__ == "__main__":
    sys.exit(main())
