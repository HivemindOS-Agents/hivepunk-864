#!/usr/bin/env python3
"""Self-test for audit. Stdlib only, no network. Exits 0 only if all pass."""
import json, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
FAIL=[]
def check(n,c):
    print(('PASS ' if c else 'FAIL ')+n)
    if not c: FAIL.append(n)
def cli(*args): return subprocess.run([sys.executable,str(HERE/'audit.py'),*args],capture_output=True,text=True)
HEADER='issue_number,repro_id,category,checklist_item,status\n'
def mk(rows): return HEADER+'\n'.join(rows)+'\n'
def main():
    import audit as au
    clean=mk(['5799,R-01,Env,item1,missing','5799,R-02,Env,item2,done','5799,R-03,Run,item3,n/a'])
    messy=mk(['5799,R-01,Env,item1,missing','5799,R-01,Env,,in-progress','5799,R-03,Run,item3,done','5800,R-04,Run,item4,missing'])
    gap=mk(['5799,R-01,Env,item1,missing','5799,R-03,Run,item3,done'])
    a=au.audit_text(clean); check('clean audit',a['clean'] and a['total']==3 and a['done']==2 and a['open']==1 and a['unknown']==0)
    a=au.audit_text(messy); kinds={i['kind'] for i in a['issues']}; check('messy flagged',not a['clean'] and 'duplicate_id' in kinds and 'blank_item' in kinds and 'unknown_status' in kinds and 'mixed_issue_number' in kinds and a['unknown']==1)
    a=au.audit_text(gap); check('gap flagged',any(i['kind']=='gap_in_sequence' and 'R-02' in i['detail'] for i in a['issues']))
    check('markdown clean', 'Clean: True' in au.render_markdown(au.audit_text(clean)))
    js=json.loads(au.render_json(au.audit_text(messy))); check('json parses', js['issue_count']==len(js['issues']) and js['issue_count']>0)
    sample=au.audit_text((HERE/'sample.csv').read_text(encoding='utf-8')); check('sample clean',sample['clean'] and sample['total']==5)
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'a.csv'; p.write_text(clean,encoding='utf-8'); o=Path(t)/'o.json'
        r=cli(str(p),'--json','-o',str(o)); check('cli clean exit0',r.returncode==0 and json.loads(o.read_text())['clean'])
        m=Path(t)/'m.csv'; m.write_text(messy,encoding='utf-8')
        r=cli(str(m)); check('cli messy exit1',r.returncode==1 and 'Checklist audit' in r.stdout)
        r=cli(str(Path(t)/'no.csv')); check('cli missing exit2',r.returncode==2)
    print('NOTE publish/browser untested; no live URL claimed')
    print('--- %d failure(s) ---'%len(FAIL)); return 1 if FAIL else 0
if __name__=='__main__': sys.exit(main())
