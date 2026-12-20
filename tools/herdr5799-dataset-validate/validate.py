#!/usr/bin/env python3
"""Offline validator for the herdr-5799 dataset folder. Stdlib only.

Usage: validate.py DATASET_DIR
Exit 0 valid, 1 validation failure, 2 missing path.
"""
import csv
import sys
from pathlib import Path

LABELS = {"FACT", "DERIVED", "UNKNOWN"}
REQUIRED = ["claim_label", "source_url"]
CHECKLIST = 15


def validate(ds):
    """Return (code, message)."""
    ds = Path(ds)
    if not ds.is_dir():
        return 2, "missing dataset-dir: %s" % ds
    readme = ds / "README.md"
    if not readme.is_file():
        return 2, "missing README.md: %s" % readme
    if not readme.read_text(encoding="utf-8").strip():
        return 1, "README.md empty"
    data = ds / "data"
    if not data.is_dir():
        return 2, "missing data/: %s" % data
    files = sorted(data.glob("*.csv"))
    if not files:
        return 1, "data/ has no CSV"
    rows = []
    for f in files:
        try:
            with open(f, newline="", encoding="utf-8") as h:
                rd = csv.DictReader(h)
                if not rd.fieldnames:
                    return 1, "%s has no header row" % f.name
                miss = [c for c in REQUIRED if c not in rd.fieldnames]
                if miss:
                    return 1, "%s missing columns: %s" % (f.name, miss)
                rows.extend(rd)
        except (OSError, UnicodeDecodeError, csv.Error) as e:
            return 1, "%s unreadable: %s" % (f.name, e)
    errs = []
    facts = 0
    for i, r in enumerate(rows, 2):
        lab = (r.get("claim_label") or "").strip()
        url = (r.get("source_url") or "").strip()
        if lab not in LABELS:
            errs.append("row %d: bad claim_label %r" % (i, lab))
        if not url.startswith(("http://", "https://")):
            errs.append("row %d: bad source_url %r" % (i, url))
        if lab == "FACT" and any("5799" in (v or "") for v in r.values()):
            facts += 1
    if errs:
        return 1, "; ".join(errs[:5])
    if facts != 1:
        return 1, "expected 1 FACT row mentioning 5799, found %d" % facts
    checklist = len(rows) - facts
    if checklist != CHECKLIST:
        return 1, "expected %d checklist rows, found %d" % (CHECKLIST, checklist)
    return 0, "valid: %d checklist rows + 1 5799 fact row" % checklist


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: validate.py DATASET_DIR")
        return 2
    code, msg = validate(argv[0])
    print(("PASS " if code == 0 else "FAIL ") + msg)
    return code


if __name__ == "__main__":
    sys.exit(main())
