#!/usr/bin/env python3
"""Self-test for checklist_diff. Stdlib only, no network. Exits 0 only if all pass."""
import json, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
FAIL = []
def check(n, c):
    print(('PASS ' if c else 'FAIL ') + n)
    if not c: FAIL.append(n)
def cli(*args):
    return subprocess.run([sys.executable, str(HERE / 'checklist_diff.py'), *args], capture_output=True, text=True)
H = 'issue_number,repro_id,category,checklist_item,status\n'
def mk(rows): return H + '\n'.join(rows) + '\n'
SAMPLE_B = H + '5799,R-01,Environment,Record OS version,done\n5799,R-02,Environment,Record terminal,done\n5799,R-04,Setup,Note config,n/a\n5799,R-05,Repro,Run minimal repro,missing\n5799,R-06,Repro,Capture logs,missing\n'
def main():
    import checklist_diff as cd
    a = mk(['5799,R-01,Env,item1,missing', '5799,R-02,Env,item2,done', '5799,R-03,Run,item3,missing'])
    b = mk(['5799,R-01,Env,item1,done', '5799,R-02,Env,item2,done', '5799,R-04,Run,item4,missing'])
    d = cd.diff_texts(a, a); check('identical', d['identical'] and d['transition_counts'] == {} and d['category_filter'] is None)
    d = cd.diff_texts(a, b); check('added removed', d['added'] == ['R-04'] and d['removed'] == ['R-03'])
    check('changed+transitions', d['changed_count'] == 1 and d['status_transitions'] == ['R-01: missing -> done'] and d['transition_counts'] == {'missing -> done': 1})
    check('markdown', 'Transition counts' in cd.render_markdown(d) and 'missing -> done: 1' in cd.render_markdown(d))
    js = json.loads(cd.render_json(d)); check('json parses', js['transition_counts'] == {'missing -> done': 1})
    d2 = cd.diff_texts(a, b, category='Run'); check('category filter', d2['added'] == ['R-04'] and d2['removed'] == ['R-03'] and d2['changed'] == [] and d2['old_count'] == 1 and d2['new_count'] == 1 and d2['category_filter'] == 'Run')
    d3 = cd.diff_texts(a, b, category='Env'); check('category env', d3['added'] == [] and d3['changed_count'] == 1 and d3['status_transitions'] == ['R-01: missing -> done'])
    d4 = cd.diff_texts(a, b, category='Nope'); check('category no-match identical', d4['identical'] and d4['old_count'] == 0)
    # category change counts via old or new category
    co = mk(['5799,R-01,Env,item1,missing']); cn = mk(['5799,R-01,Setup,item1,missing'])
    check('category via new', cd.diff_texts(co, cn, category='Setup')['changed_count'] == 1)
    check('category via old', cd.diff_texts(co, cn, category='Env')['changed_count'] == 1)
    check('status-only ignores category', cd.diff_texts(co, cn, status_only=True)['identical'])
    try:
        cd.diff_texts(a, 'repro_id,category\nR-01,Env\n'); check('missing-column raises', False)
    except ValueError as e: check('missing-column raises', 'missing columns' in str(e))
    try:
        cd.diff_texts(a, mk(['5799,R-01,Env,x,missing', '5799,R-01,Env,y,done'])); check('duplicate raises', False)
    except ValueError as e: check('duplicate raises', 'duplicate' in str(e))
    sa = (HERE / 'sample_a.csv').read_text(encoding='utf-8')
    sbp = HERE / 'sample_b.csv'; sb = sbp.read_text(encoding='utf-8') if sbp.exists() else SAMPLE_B
    check('embedded sample_b matches', sb.strip() == SAMPLE_B.strip())
    d = cd.diff_texts(sa, sb); check('samples diff', d['added'] == ['R-06'] and d['removed'] == ['R-03'] and d['changed_count'] == 2 and d['transition_counts'] == {'missing -> done': 1})
    d = cd.diff_texts(sa, sb, category='Repro'); check('samples category Repro', d['added'] == ['R-06'] and d['removed'] == [] and d['changed'] == [])
    with tempfile.TemporaryDirectory() as t:
        p1 = Path(t) / 'a.csv'; p2 = Path(t) / 'b.csv'; bad = Path(t) / 'bad.csv'
        p1.write_text(a, encoding='utf-8'); p2.write_text(b, encoding='utf-8'); bad.write_text('repro_id,category\nR-01,Env\n', encoding='utf-8')
        r = cli(str(p1), str(p1)); check('cli identical exit0', r.returncode == 0)
        r = cli(str(p1), str(p2), '--json'); check('cli diff json exit1', r.returncode == 1 and json.loads(r.stdout)['transition_counts'] == {'missing -> done': 1})
        r = cli(str(p1), str(p2), '--category', 'Run', '--json'); check('cli category exit1', r.returncode == 1 and json.loads(r.stdout)['added'] == ['R-04'])
        r = cli(str(p1), str(p2), '--category=Nope'); check('cli category no-match exit0', r.returncode == 0)
        r = cli(str(p1), str(p2), '--category'); check('cli category missing value exit2', r.returncode == 2)
        r = cli(str(p1), str(p2), '--status-only', '--json'); check('cli status-only', r.returncode == 1 and json.loads(r.stdout)['status_transitions'] == ['R-01: missing -> done'])
        o = Path(t) / 'o.md'; r = cli(str(p1), str(p2), '-o', str(o)); check('cli -o exit1', r.returncode == 1 and 'Checklist diff' in o.read_text(encoding='utf-8'))
        r = cli(str(p1), str(bad)); check('cli missing-column exit2', r.returncode == 2)
        r = cli(str(Path(t) / 'no.csv'), str(p2)); check('cli missing-file exit2', r.returncode == 2)
        r = cli(str(p1)); check('cli one-arg exit2', r.returncode == 2)
        r = cli(str(p1), str(p2), '--bogus'); check('cli bad-arg exit2', r.returncode == 2)
    print('NOTE publish/browser untested; no live URL claimed')
    print('--- %d failure(s) ---' % len(FAIL)); return 1 if FAIL else 0
if __name__ == '__main__':
    sys.exit(main())
