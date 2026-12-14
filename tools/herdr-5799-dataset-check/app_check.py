#!/usr/bin/env python3
"""Offline checker for the herdr-5799 dataset. Stdlib only, no network.

Passes (exit 0) only when the CSV has exactly 15 checklist rows
(steps 1..15, each once), at least 1 fact row referencing herdr
issue 5799, every row labelled FACT/DERIVED/UNKNOWN, and every row
carrying an http(s) source URL. Otherwise exit 1 (checks failed)
or 2 (unreadable / malformed file).

Usage: python3 app_check.py [PATH] [--json]
Default PATH: data/dataset.csv beside this file.
"""
import argparse, csv, json, sys
from pathlib import Path

LABELS = {"FACT", "DERIVED", "UNKNOWN"}
EXPECTED = ["row_type", "step", "title", "claim_label", "source_url", "detail"]
SRC240 = "https://github.com/HivemindOS-Agents/bee-scouts/issues/240"
SRC261 = "https://github.com/HivemindOS-Agents/bee-scouts/issues/261"

def check(path):
    p = Path(path)
    errors = []
    rows = []
    if not p.is_file():
        return {"ok": False, "path": str(p), "checklist_count": 0,
                "fact_5799_count": 0, "total_rows": 0,
                "errors": ["file not found: %s" % p]}
    try:
        with p.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != EXPECTED:
                errors.append("header must be exactly: %s (got %r)" % (",".join(EXPECTED), reader.fieldnames))
            else:
                rows = list(reader)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return {"ok": False, "path": str(p), "checklist_count": 0,
                "fact_5799_count": 0, "total_rows": 0, "errors": ["unreadable CSV: %s" % exc]}
    checklist, fact5799 = [], 0
    for i, r in enumerate(rows, start=2):
        vals = {k: (r.get(k) or "").strip() for k in EXPECTED}
        if vals["claim_label"] not in LABELS:
            errors.append("row %d: claim_label %r not FACT/DERIVED/UNKNOWN" % (i, vals["claim_label"]))
        if not vals["source_url"].startswith(("http://", "https://")):
            errors.append("row %d: source_url must be http(s) URL" % i)
        if not vals["title"] or not vals["detail"]:
            errors.append("row %d: title and detail are required" % i)
        if vals["row_type"] == "checklist":
            checklist.append(vals)
        elif vals["row_type"] == "fact":
            blob = " ".join(vals.values()).lower()
            if "5799" in blob:
                fact5799 += 1
        else:
            errors.append("row %d: row_type %r must be checklist or fact" % (i, vals["row_type"]))
    if len(checklist) != 15:
        errors.append("checklist rows: %d (expected exactly 15)" % len(checklist))
    steps = []
    for r in checklist:
        try:
            steps.append(int(r["step"]))
        except ValueError:
            errors.append("checklist step %r is not an integer" % r["step"])
    if sorted(steps) != list(range(1, 16)):
        errors.append("checklist steps must be 1..15 each once (got %s)" % sorted(steps))
    if fact5799 < 1:
        errors.append("fact rows referencing herdr issue 5799: %d (expected >=1)" % fact5799)
    return {"ok": not errors, "path": str(p), "checklist_count": len(checklist),
            "fact_5799_count": fact5799, "total_rows": len(rows), "errors": errors}

def main(argv=None):
    ap = argparse.ArgumentParser(description="Offline gate: passes only with exactly 15 checklist rows plus >=1 fact row referencing herdr issue 5799.")
    ap.add_argument("path", nargs="?", default=None, help="CSV to check (default: data/dataset.csv beside this file)")
    ap.add_argument("--json", action="store_true", help="Emit a JSON verdict instead of plain text")
    a = ap.parse_args(argv)
    target = a.path or str(Path(__file__).resolve().parent / "data" / "dataset.csv")
    res = check(target)
    if a.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        print("%s %s checklist=%d fact5799=%d rows=%d" % ("PASS" if res["ok"] else "FAIL", res["path"], res["checklist_count"], res["fact_5799_count"], res["total_rows"]))
        for e in res["errors"]:
            print("ERROR: " + e)
    if res["ok"]:
        return 0
    return 2 if res["checklist_count"] == 0 and res["total_rows"] == 0 and res["errors"] and "not found" in res["errors"][0] or "unreadable" in (res["errors"][0] if res["errors"] else "") else 1

if __name__ == "__main__":
    sys.exit(main())
