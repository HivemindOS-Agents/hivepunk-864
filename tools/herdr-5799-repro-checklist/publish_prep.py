#!/usr/bin/env python3
"""Offline publish-prep for the herdr-5799 dataset. Stdlib only, no network.

Reads its own embedded copy of the dataset CSV (DATASET_CSV below, the
15-checklist-row plus fact-row dataset), or a CSV given with --csv.
Validates: exactly 15 checklist rows steps 1-15 in order, at least one
fact row whose source_url contains 5799, every row claim_label in
FACT/DERIVED/UNKNOWN, every row a non-empty http(s) source_url.
On success writes a staging folder containing:
  dataset.csv  (bytes unchanged from the source)
  README.md    (Hugging Face dataset card for
                hivepunk-864-6951a40d/herdr-5799-dataset)
  manifest.json (SHA-256 hashes and row counts)
No network calls, no upload, no token use.
Exit 0 pass, 1 validation failure, 2 usage/missing/refused.
"""
import argparse, csv, hashlib, io, json, re, sys
from pathlib import Path

TARGET_REPO = "hivepunk-864-6951a40d/herdr-5799-dataset"
LABELS = {"FACT", "DERIVED", "UNKNOWN"}
URL_RE = re.compile(r"^https?://[^\s]+$")

# Own copy of the dataset CSV, copied unchanged from the checked dataset
# (15 checklist rows steps 1-15, 2 fact rows, one fact row with 5799 URL).
DATASET_CSV = '''row_type,step,title,claim_label,source_url,detail
checklist,1,Record herdr version and build,FACT,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Capture herdr --version output before any repro attempt"
checklist,2,Repeat failure from a clean session,UNKNOWN,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Start fresh; note whether issue 5799 symptom recurs"
checklist,3,Record client connect and disconnect timing,UNKNOWN,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Log timestamps for server stays-running behaviour"
checklist,4,Check background server survives client exit,UNKNOWN,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Disconnect client; confirm server process still listed"
checklist,5,Reconnect and list existing panes,UNKNOWN,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Pane list after reconnect compared with before"
checklist,6,Verify shell state persists in a pane,UNKNOWN,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Set a shell variable; reconnect; echo it"
checklist,7,Record exact commands and exit codes,FACT,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Every step run logs command plus exit code"
checklist,8,Test with a second agent CLI if available,UNKNOWN,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Same pane survival check in a second CLI"
checklist,9,Capture server log around disconnect,UNKNOWN,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Timestamped log excerpt attached as evidence"
checklist,10,Note OS and terminal in use,FACT,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"OS version and terminal name recorded verbatim"
checklist,11,Reduce to smallest failing sequence,DERIVED,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Minimal steps derived from steps 1-10 notes"
checklist,12,Mark each result FACT DERIVED or UNKNOWN,FACT,https://github.com/HivemindOS-Agents/bee-scouts/issues/240,"No unlabelled claim enters the dataset"
checklist,13,Attach a source URL to every row,FACT,https://github.com/HivemindOS-Agents/bee-scouts/issues/240,"Source URL column non-empty and http(s) on all rows"
checklist,14,Run this offline checker and keep output,DERIVED,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"python3 app_check.py --json must exit 0"
checklist,15,State what remains unconfirmed upstream,UNKNOWN,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"List anything not verified against herdrdev/herdr directly"
fact,,Herdr issue 5799 is the subject of this dataset,FACT,https://github.com/herdrdev/herdr/issues/5799,"Fact row referencing herdr issue 5799 (https://github.com/herdrdev/herdr/issues/5799)"
fact,,Bee-scouts issue 261 scopes the 15-step repro,FACT,https://github.com/HivemindOS-Agents/bee-scouts/issues/261,"Scoped checklist context for herdr issue 5799 work"
'''

def _norm(r):
    out = {}
    for k, v in (r or {}).items():
        out[(k or "").strip().lstrip("\ufeff").strip().lower()] = v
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
            if "5799" in src: fact_5799 += 1
        else:
            errors.append(f"row {i}: row_type must be checklist or fact, got {rt!r}")
    if checklist != [str(n) for n in range(1, 16)]:
        errors.append(f"checklist rows must be exactly steps 1-15 in order, got {checklist!r}")
    if facts == 0: errors.append("zero fact rows")
    if fact_5799 == 0: errors.append("no fact row referencing herdr issue 5799")
    counts = {"total_rows": len(rows), "checklist_rows": len(checklist), "fact_rows": facts, "fact_rows_5799": fact_5799}
    return errors, counts

def dataset_card(counts):
    return (
        "---\nlanguage:\n- en\npretty_name: herdr-5799-dataset\n"
        "tags:\n- herdr\n- issue-5799\n- checklist\n"
        "configs:\n- config_name: default\n  data_files: dataset.csv\n---\n\n"
        f"# herdr-5799-dataset\n\nTarget repository: `{TARGET_REPO}` "
        f"(https://huggingface.co/datasets/{TARGET_REPO}).\n\n"
        "Offline-prepared copy of a 15-step repro checklist plus fact rows "
        "about herdr issue 5799 (https://github.com/herdrdev/herdr/issues/5799).\n\n"
        f"Rows: {counts['total_rows']} total, {counts['checklist_rows']} checklist "
        f"(steps 1-15), {counts['fact_rows']} fact, {counts['fact_rows_5799']} fact row(s) referencing 5799.\n\n"
        "## Columns\n\n`row_type, step, title, claim_label, source_url, detail`. "
        "Every row has claim_label FACT, DERIVED, or UNKNOWN and an http(s) source_url.\n\n"
        "## Limitations\n\nClaim labels are as recorded in the CSV; upstream herdr claims "
        "were not re-verified when this staging folder was prepared. Untested: "
        "Hugging Face rendering of this card.\n"
    )

def make_staging(csv_bytes, dest):
    text = csv_bytes.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    errors, counts = check_rows(rows)
    if errors:
        return {"ok": False, "errors": errors, "counts": counts}, 1
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()):
        return {"ok": False, "errors": [f"staging folder not empty, refusing: {dest}"], "counts": counts}, 2
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "dataset.csv").write_bytes(csv_bytes)  # unchanged bytes
    card = dataset_card(counts)
    (dest / "README.md").write_text(card, encoding="utf-8")
    manifest = {
        "target_repo": TARGET_REPO,
        "dataset_url": f"https://huggingface.co/datasets/{TARGET_REPO}",
        "counts": counts,
        "sha256": {
            "dataset.csv": hashlib.sha256(csv_bytes).hexdigest(),
            "README.md": hashlib.sha256(card.encode("utf-8")).hexdigest(),
        },
        "files": ["dataset.csv", "README.md", "manifest.json"],
        "network_upload_token_use": "none",
    }
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"ok": True, "errors": [], "counts": counts, "staging": str(dest), "manifest": manifest}, 0

def main(argv=None):
    p = argparse.ArgumentParser(description="Validate herdr-5799 dataset and stage a Hugging Face dataset folder offline")
    p.add_argument("--csv", default=None, help="CSV path (default: embedded own copy DATASET_CSV)")
    p.add_argument("--staging", default="staging", help="Staging output folder (default: staging)")
    p.add_argument("--check-only", action="store_true", help="Validate only; write nothing")
    p.add_argument("--json", action="store_true", help="Emit JSON verdict")
    a = p.parse_args(argv)
    if a.csv:
        path = Path(a.csv)
        if not path.is_file():
            res = {"ok": False, "errors": ["file not found"], "counts": {}}
            print(json.dumps(res, indent=2, sort_keys=True) if a.json else f"FAIL {path}: file not found")
            return 2
        try: csv_bytes = path.read_bytes()
        except OSError as e:
            print(json.dumps({"ok": False, "errors": [str(e)], "counts": {}}, indent=2) if a.json else f"FAIL {e}")
            return 2
    else:
        csv_bytes = DATASET_CSV.encode("utf-8")
    if a.check_only:
        rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
        errors, counts = check_rows(rows)
        res = {"ok": not errors, "errors": errors, "counts": counts, "check_only": True}
        print(json.dumps(res, indent=2, sort_keys=True) if a.json else ("PASS " if res["ok"] else "FAIL ") + f"checklist={counts['checklist_rows']} fact={counts['fact_rows']} fact5799={counts['fact_rows_5799']}")
        return 0 if not errors else 1
    res, code = make_staging(csv_bytes, a.staging)
    if a.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        print(("PASS " if res["ok"] else "FAIL ") + f"staging={a.staging} checklist={res.get('counts',{}).get('checklist_rows')} fact5799={res.get('counts',{}).get('fact_rows_5799')}")
        for e in res["errors"]: print("ERROR: " + e)
    return code

if __name__ == "__main__":
    sys.exit(main())
