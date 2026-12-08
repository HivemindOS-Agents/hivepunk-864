#!/usr/bin/env python3
"""Offline audit for a checklist CSV. UNTESTED until runner runs self_test.py.

Stdlib only, no network. Reads a CSV with columns:
  issue_number, repro_id, category, checklist_item, status
Flags: duplicate repro_id, blank checklist_item/category, non-contiguous
R-xx id sequence, mixed issue_number values, unknown status (never
counted as complete/open). Counts done/n/a as complete, missing/blank as open.

Usage:
  python3 audit.py [csv] [--json] [--md] [-o out]
  python3 audit.py sample.csv --json

Exit 0 clean, 1 issues found, 2 missing/malformed/unwritable.
"""
import csv, io, json, re, sys
from collections import Counter, OrderedDict
from pathlib import Path
HERE=Path(__file__).resolve().parent
DEFAULT=HERE/'sample.csv'
REQUIRED=('issue_number','repro_id','category','checklist_item','status')
COMPLETE={'done','n/a'}
OPEN={'missing',''}
ID_RE=re.compile(r'^R-(\d+)$')
def rows_from_text(text):
    r=csv.DictReader(io.StringIO(text,newline=''))
    if r.fieldnames is None: raise ValueError('csv has no header')
    miss=[c for c in REQUIRED if c not in r.fieldnames]
    if miss: raise ValueError('csv missing columns: '+','.join(miss))
    return list(r)
def audit(rows):
    issues=[]; counts=Counter(); ids=[]; issues_nums=set()
    for i,row in enumerate(rows,1):
        rid=(row.get('repro_id') or '').strip(); ids.append(rid)
        st=(row.get('status') or '').strip().lower()
        if st in COMPLETE: counts['done']+=1
        elif st in OPEN: counts['open']+=1
        else: counts['unknown']+=1; issues.append({'row':i,'repro_id':rid,'kind':'unknown_status','detail':(row.get('status') or '').strip()})
        if not (row.get('checklist_item') or '').strip(): issues.append({'row':i,'repro_id':rid,'kind':'blank_item','detail':'checklist_item is blank'})
        if not (row.get('category') or '').strip(): issues.append({'row':i,'repro_id':rid,'kind':'blank_category','detail':'category is blank'})
        if not rid: issues.append({'row':i,'repro_id':rid,'kind':'blank_id','detail':'repro_id is blank'})
        num=(row.get('issue_number') or '').strip()
        if num: issues_nums.add(num)
    for rid,c in Counter(ids).items():
        if rid and c>1: issues.append({'row':0,'repro_id':rid,'kind':'duplicate_id','detail':f'{rid} appears {c} times'})
    nums=[]; bad=[]
    for rid in ids:
        m=ID_RE.match(rid)
        if m: nums.append(int(m.group(1)))
        elif rid: bad.append(rid)
    if bad: issues.append({'row':0,'repro_id':'','kind':'bad_id_format','detail':'ids not matching R-xx: '+','.join(bad)})
    if nums:
        expected=list(range(min(nums),max(nums)+1)); missing=[f'R-{n:02d}' for n in expected if n not in set(nums)]
        if missing: issues.append({'row':0,'repro_id':'','kind':'gap_in_sequence','detail':'missing ids: '+','.join(missing)})
    if len(issues_nums)>1: issues.append({'row':0,'repro_id':'','kind':'mixed_issue_number','detail':'issue_numbers: '+','.join(sorted(issues_nums))})
    return {'total':len(rows),'done':counts.get('done',0),'open':counts.get('open',0),'unknown':counts.get('unknown',0),'ids':ids,'issue_numbers':sorted(issues_nums),'issue_count':len(issues),'issues':issues,'clean':len(issues)==0}
def audit_text(text): return audit(rows_from_text(text))
def render_markdown(a):
    lines=['# Checklist audit','',f"Total: {a['total']} Done: {a['done']} Open: {a['open']} Unknown: {a['unknown']} Issues: {a['issue_count']} Clean: {a['clean']}",'',f"Issue numbers: {', '.join(a['issue_numbers']) or 'none'}",'','| Row | ID | Kind | Detail |','|---|---|---|---|']
    for it in a['issues']: lines.append(f"| {it['row']} | {it['repro_id']} | {it['kind']} | {it['detail']} |")
    if not a['issues']: lines.append('| - | - | clean | - |')
    lines.append('')
    return '\n'.join(lines)
def render_json(a): return json.dumps(a,indent=2)+'\n'
def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv); inp=DEFAULT; out=None; fmt='md'; i=0
    while i<len(args):
        a=args[i]
        if a=='--json': fmt='json'; i+=1
        elif a=='--md': fmt='md'; i+=1
        elif a in ('-o','--out'):
            if i+1>=len(args): sys.stderr.write('audit: -o needs a path\n'); return 2
            out=args[i+1]; i+=2
        elif a in ('-h','--help'): sys.stdout.write(__doc__); return 0
        else: inp=Path(a); i+=1
    try:
        a=audit_text(Path(inp).read_text(encoding='utf-8'))
        text=render_json(a) if fmt=='json' else render_markdown(a)
        if out: Path(out).write_text(text,encoding='utf-8',newline='')
    except (OSError,ValueError) as e: sys.stderr.write('audit: '+str(e)+'\n'); return 2
    if a['issues']: sys.stderr.write(f"audit: {a['issue_count']} issue(s) found\n")
    sys.stdout.write(text); return 0 if a['clean'] else 1
if __name__=='__main__': sys.exit(main())
