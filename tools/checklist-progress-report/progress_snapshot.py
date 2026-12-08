#!/usr/bin/env python3
"""Offline progress snapshot for a checklist CSV. UNTESTED until runner runs self_test.py.

Stdlib only, no network. Reads a CSV with columns:
  issue_number, repro_id, category, checklist_item, status
Counts rows as complete (done/n/a), open (missing/blank), or unknown
(any other status, flagged never counted as complete/open).

Usage:
  python3 progress_snapshot.py [csv] [--json] [--md] [-o out]
  python3 progress_snapshot.py sample.csv --json

Exit 0 readable+processed, 2 missing/malformed/unwritable.
"""
import csv, io, json, sys
from collections import OrderedDict
from pathlib import Path
HERE=Path(__file__).resolve().parent
DEFAULT=HERE/'sample.csv'
REQUIRED=('issue_number','repro_id','category','checklist_item','status')
COMPLETE={'done','n/a'}
OPEN={'missing',''}
def rows_from_text(text):
    r=csv.DictReader(io.StringIO(text,newline=''))
    if r.fieldnames is None: raise ValueError('csv has no header')
    miss=[c for c in REQUIRED if c not in r.fieldnames]
    if miss: raise ValueError('csv missing columns: '+','.join(miss))
    return list(r)
def _st(row): return (row.get('status') or '').strip().lower()
def _cat(row): return (row.get('category') or '').strip() or '(uncategorised)'
def summarize(rows):
    cats=OrderedDict()
    total=done=open_n=unknown=0; open_ids=[]; unknown_rows=[]
    for row in rows:
        total+=1; cat=_cat(row); st=_st(row)
        d=cats.setdefault(cat,{'category':cat,'total':0,'done':0,'open':0,'unknown':0})
        d['total']+=1
        rid=(row.get('repro_id') or '').strip()
        if st in COMPLETE: done+=1; d['done']+=1
        elif st in OPEN: open_n+=1; d['open']+=1; open_ids.append(rid)
        else: unknown+=1; d['unknown']+=1; unknown_rows.append({'repro_id':rid,'status':(row.get('status') or '').strip()})
    pct=round(100.0*done/total,1) if total else 0.0
    return {'total':total,'done':done,'open':open_n,'unknown':unknown,'percent_done':pct,'open_ids':open_ids,'unknown_rows':unknown_rows,'by_category':list(cats.values())}
def summarize_text(text): return summarize(rows_from_text(text))
def render_markdown(s):
    lines=['# Checklist progress snapshot','',f"Total: {s['total']}  Done: {s['done']}  Open: {s['open']}  Unknown: {s['unknown']}  Percent done: {s['percent_done']}%",'','| Category | Total | Done | Open | Unknown |','|---|---|---|---|---|']
    for c in s['by_category']: lines.append(f"| {c['category']} | {c['total']} | {c['done']} | {c['open']} | {c['unknown']} |")
    lines+=['','Open ids:']
    lines+=[f"- {i}" for i in s['open_ids']] or ['- none']
    if s['unknown_rows']:
        lines+=['','Unknown rows:']
        lines+=[f"- {r['repro_id']} ({r['status']})" for r in s['unknown_rows']]
    lines.append('')
    return '\n'.join(lines)
def render_json(s): return json.dumps(s,indent=2)+'\n'
def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv); inp=DEFAULT; out=None; fmt='md'; i=0
    while i<len(args):
        a=args[i]
        if a=='--json': fmt='json'; i+=1
        elif a=='--md': fmt='md'; i+=1
        elif a in ('-o','--out'):
            if i+1>=len(args): sys.stderr.write('progress_snapshot: -o needs a path\n'); return 2
            out=args[i+1]; i+=2
        elif a in ('-h','--help'): sys.stdout.write(__doc__); return 0
        else: inp=Path(a); i+=1
    try:
        s=summarize_text(Path(inp).read_text(encoding='utf-8'))
        text=render_json(s) if fmt=='json' else render_markdown(s)
        if out: Path(out).write_text(text,encoding='utf-8',newline='')
    except (OSError,ValueError) as e: sys.stderr.write('progress_snapshot: '+str(e)+'\n'); return 2
    if s['unknown_rows']: sys.stderr.write(f"progress_snapshot: {s['unknown']} unknown status row(s) flagged\n")
    sys.stdout.write(text); return 0
if __name__=='__main__': sys.exit(main())
