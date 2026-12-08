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
def main():
    import checklist_diff as cd
    a = mk(['5799,R-01,Env,item1,missing', '5799,R-02,Env,item2,done', '5799,R-03,Run,item3,missing'])
    b = mk(['5799,R-01,Env,item1,done', '5799,R-02,Env,item2,done', '5799,R-04,Run,item4,missing'])
    d = cd.diff_texts(a, a); check('identical', d['identical'] and d['added'] == [] and d['removed'] == [] and d['changed'] == [] and d['status_transitions'] == [])
    d = cd.diff_texts(a, b); check('added removed', d['added'] == ['R-04'] and d['removed'] == ['R-03'])
    check('changed', d['changed_count'] == 1 and d['changed'][0]['repro_id'] == 'R-01' and d['changed'][0]['changes'][0]['field'] == 'status' and d['changed'][0]['changes'][0]['old'] == 'missing' and d['changed'][0]['changes'][0]['new'] == 'done')
    check('status_transitions', d['status_transitions'] == ['R-01: missing -> done'])
    check('markdown', '## Added' in cd.render_markdown(d) and 'R-04' in cd.render_markdown(d) and '## Status transitions' in cd.render_markdown(d) and 'R-01: missing -> done' in cd.render_markdown(d))
    js = json.loads(cd.render_json(d)); check('json parses', js['added_count'] == 1 and js['removed_count'] == 1 and js['status_transitions'] == ['R-01: missing -> done'])
    cat_only_old = mk(['5799,R-01,Env,item1,missing'])
    cat_only_new = mk(['5799,R-01,Setup,item1,missing'])
    d2 = cd.diff_texts(cat_only_old, cat_only_new); check('category change full', d2['changed_count'] == 1 and d2['status_transitions'] == [])
    d3 = cd.diff_texts(cat_only_old, cat_only_new, status_only=True); check('category change status-only identical', d3['identical'] and d3['changed_count'] == 0 and d3['status_only'])
    d4 = cd.diff_texts(a, b, status_only=True); check('status-only keeps status change', d4['changed_count'] == 1 and d4['status_transitions'] == ['R-01: missing -> done'] and d4['added'] == ['R-04'])
    try:
        cd.diff_texts(a, 'repro_id,category\nR-01,Env\n'); check('missing-column raises', False)
    except ValueError as e:
        check('missing-column raises', 'missing columns' in str(e))
    try:
        cd.diff_texts(a, mk(['5799,R-01,Env,x,missing', '5799,R-01,Env,y,done'])); check('duplicate raises', False)
    except ValueError as e:
        check('duplicate raises', 'duplicate' in str(e))
    sa = (HERE / 'sample_a.csv').read_text(encoding='utf-8'); sb = (HERE / 'sample_b.csv').read_text(encoding='utf-8')
    d = cd.diff_texts(sa, sb); check('samples diff', d['added'] == ['R-06'] and d['removed'] == ['R-03'] and d['changed_count'] == 2 and [c['repro_id'] for c in d['changed']] == ['R-01', 'R-04'] and d['status_transitions'] == ['R-01: missing -> done'])
    d = cd.diff_texts(sa, sb, status_only=True); check('samples status-only', d['changed_count'] == 1 and d['changed'][0]['repro_id'] == 'R-01')
    with tempfile.TemporaryDirectory() as t:
        p1 = Path(t) / 'a.csv'; p2 = Path(t) / 'b.csv'; bad = Path(t) / 'bad.csv'
        p1.write_text(a, encoding='utf-8'); p2.write_text(b, encoding='utf-8'); bad.write_text('repro_id,category\nR-01,Env\n', encoding='utf-8')
        r = cli(str(p1), str(p1)); check('cli identical exit0', r.returncode == 0 and 'Identical: True' in r.stdout)
        r = cli(str(p1), str(p2)); check('cli diff exit1', r.returncode == 1 and '## Removed' in r.stdout and 'R-01: missing -> done' in r.stdout)
        r = cli(str(p1), str(p2), '--json'); check('cli diff json exit1', r.returncode == 1 and json.loads(r.stdout)['added'] == ['R-04'])
        r = cli(str(p1), str(p2), '--status-only', '--json'); check('cli status-only json', r.returncode == 1 and json.loads(r.stdout)['status_transitions'] == ['R-01: missing -> done'])
        o = Path(t) / 'o.md'; r = cli(str(p1), str(p2), '-o', str(o)); check('cli -o exit1', r.returncode == 1 and 'Checklist diff' in o.read_text(encoding='utf-8'))
        r = cli(str(p1), str(bad)); check('cli missing-column exit2', r.returncode == 2)
        r = cli(str(Path(t) / 'no.csv'), str(p2)); check('cli missing-file exit2', r.returncode == 2)
        r = cli(str(p1)); check('cli one-arg exit2', r.returncode == 2)
        r = cli(str(p1), str(p2), '--bogus'); check('cli bad-arg exit2', r.returncode == 2)
    print('NOTE publish/browser untested; no live URL claimed')
    print('--- %d failure(s) ---' % len(FAIL)); return 1 if FAIL else 0
if __name__ == '__main__':
    sys.exit(main())
