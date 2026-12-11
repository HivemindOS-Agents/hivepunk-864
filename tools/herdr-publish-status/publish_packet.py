#!/usr/bin/env python3
"""Build an offline publish packet for herdr-5799-dataset. Stdlib only.

Reads a source folder exactly as-is (README.md plus data/), validates
the herdr CSV (columns issue_number,repro_id,category,checklist_item,
status and 15 data rows), hashes every file, and writes outside the
source: prior_record.json (consumable by verify_publish.py) and
packet.md (human summary + exact next fetch-only command). It never
regenerates/edits the source, uploads nothing, needs no token/network,
and always records NOT PUBLISHED with no observed status.

Usage:
  python3 publish_packet.py --source DIR --out-dir DIR
Exit: 0 packet written, 1 invalid source, 2 refusal (bad args/out inside source).
"""
import argparse, csv, hashlib, json, sys
from pathlib import Path

OWNER="hivepunk-864-6951a40d"; NAME="herdr-5799-dataset"
REPO_ID=OWNER+"/"+NAME; LIVE_URL="https://huggingface.co/datasets/"+REPO_ID
COLUMNS=["issue_number","repro_id","category","checklist_item","status"]
CSV_REL="data/herdr_5799_repro_checklist.csv"; EXPECTED_ROWS=15

def sha256_file(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for c in iter(lambda:f.read(65536),b""): h.update(c)
    return h.hexdigest()

def validate(root):
    fails=[]; readme=root/"README.md"
    if not readme.is_file() or readme.stat().st_size==0: fails.append("README.md missing or empty")
    csvp=root/CSV_REL; cols=None; rows=None
    if not csvp.is_file(): fails.append("missing "+CSV_REL)
    else:
        try:
            with open(csvp,newline="",encoding="utf-8") as f:
                r=csv.DictReader(f); cols=r.fieldnames; rows=len(list(r))
        except (OSError,UnicodeDecodeError,csv.Error) as e: fails.append("CSV unreadable: %s"%e)
    if cols!=COLUMNS: fails.append("columns mismatch: %s"%(",".join(cols) if cols else "none"))
    if rows!=EXPECTED_ROWS: fails.append("row count %s expected %s"%(rows,EXPECTED_ROWS))
    return fails

def build_packet(source):
    root=Path(source); fails=validate(root); files=[]
    cands=[]
    if (root/"README.md").is_file(): cands.append(root/"README.md")
    if (root/"data").is_dir(): cands+=sorted(p for p in (root/"data").rglob("*") if p.is_file())
    for p in cands:
        e={"path":p.relative_to(root).as_posix(),"bytes":p.stat().st_size,"sha256":sha256_file(p)}
        if p.suffix.lower()==".csv":
            try:
                with open(p,newline="",encoding="utf-8") as f: e["csv_data_rows"]=len(list(csv.DictReader(f)))
            except (OSError,UnicodeDecodeError,csv.Error): e["csv_data_rows"]=None
        files.append(e)
    return {"repo_id":REPO_ID,"live_url":LIVE_URL,"expected_url":LIVE_URL,"fetched_live_url":None,"observed_http_status":None,"fetch_error":None,"publish_status":"NOT PUBLISHED","publish_as_is":True,"files":files,"verification_failures":fails,"verification_ok":not fails,"next_step":"publish data/ and README.md exactly as-is via host publish play, then: python3 verify_publish.py --record-in prior_record.json --record-out verdict.json"}

def summary(rec):
    lines=["# Publish packet (offline, NOT PUBLISHED)","",("repo_id: "+rec["repo_id"]),("expected_url: "+rec["expected_url"]+" (not fetched, not claimed)"),"publish_status: NOT PUBLISHED","","## Files as-is",""]
    for f in rec["files"]: lines.append("- %s bytes=%s sha256=%s"%(f["path"],f["bytes"],f["sha256"]))
    lines+=["","## Next (owner/host publish play, then fetch-only)","","~~~"]
    lines.append("python3 verify_publish.py --record-in prior_record.json --record-out verdict.json")
    lines.append("~~~")
    return "\n".join(lines)+"\n"

def main(argv=None):
    ap=argparse.ArgumentParser(description="Build offline prior record + summary outside source.")
    ap.add_argument("--source",required=True); ap.add_argument("--out-dir",required=True)
    a=ap.parse_args(argv); src=Path(a.source)
    if not src.is_dir(): print("FAIL not a directory: %s"%src); return 2
    out=Path(a.out_dir).resolve(); root=src.resolve()
    if out==root or root in out.parents: print("REFUSED: --out-dir must be outside --source"); return 2
    rec=build_packet(src)
    if rec["verification_failures"]:
        for f in rec["verification_failures"]: print("FAIL "+f)
        return 1
    out.mkdir(parents=True,exist_ok=True)
    (out/"prior_record.json").write_text(json.dumps(rec,indent=2)+"\n",encoding="utf-8")
    (out/"packet.md").write_text(summary(rec),encoding="utf-8")
    print("PASS packet written: %s"%out); print("repo_id=%s publish_status=%s"%(rec["repo_id"],rec["publish_status"])); print("expected_url=%s (not fetched, not claimed)"%rec["expected_url"])
    return 0

if __name__=="__main__": sys.exit(main())
