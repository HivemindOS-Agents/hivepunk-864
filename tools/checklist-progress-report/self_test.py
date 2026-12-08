#!/usr/bin/env python3
"""Self-test for progress_snapshot. Stdlib only, no network. Exits 0 only if all pass."""
import json, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
FAIL=[]
def check(n,c):
    print(('PASS ' if c else 'FAIL ')+n)
    if not c: FAIL.append(n)
def cli(*args): return subprocess.run([sys.executable,str(HERE/'progress_snapshot.py'),*args],capture_output=True,text=True)
HEADER='issue_number,repro_id,category,checklist_item,status\n'
def mk(rows): return HEADER+'\n'.join(rows)+'\n'
def main():
    import progress_snapshot as ps
    tpl=mk(['5799,R-01,Env,item1,missing','5799,R-02,Env,item2,missing','5799,R-03,Run,item3,missing'])
    done=mk(['5799,R-01,Env,item1,done','5799,R-02,Env,item2,done','5799,R-03,Run,item3,n/a'])
    bad=mk(['5799,R-01,Env,item1,missing','5799,R-02,Env,item2,in-progress','5799,R-03,Run,item3,done'])
    s=ps.summarize_text(tpl); check('all open',s['total']==3 and s['open']==3 and s['open_ids']==['R-01','R-02','R-03'] and s['percent_done']==0.0)
    s=ps.summarize_text(done); check('all done',s['done']==3 and s['open']==0 and s['percent_done']==100.0)
    s=ps.summarize_text(bad); check('unknown flagged',s['unknown']==1 and s['unknown_rows'][0]['repro_id']=='R-02' and s['done']==1 and s['open']==1)
    check('by_category', {c['category']:c for c in s['by_category']}['Env']['total']==2)
    md=ps.render_markdown(ps.summarize_text(tpl)); check('markdown', 'Percent done: 0.0%' in md and 'R-01' in md)
    js=json.loads(ps.render_json(ps.summarize_text(done))); check('json parses', js['done']==3)
    sample=ps.summarize_text((HERE/'sample.csv').read_text(encoding='utf-8')); check('sample counts', sample['total']==5 and sample['done']==2 and sample['open']==2 and sample['unknown']==1)
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'a.csv'; p.write_text(tpl,encoding='utf-8'); o=Path(t)/'o.json'
        r=cli(str(p),'--json','-o',str(o)); check('cli json exit0', r.returncode==0 and json.loads(o.read_text())['open']==3)
        r=cli(str(Path(t)/'no.csv')); check('cli missing exit2', r.returncode==2)
        r=cli(str(p)); check('cli md exit0', r.returncode==0 and 'Checklist progress' in r.stdout)
    print('NOTE publish/browser untested; no live URL claimed')
    print('--- %d failure(s) ---'%len(FAIL)); return 1 if FAIL else 0
if __name__=='__main__': sys.exit(main())
