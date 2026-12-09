#!/usr/bin/env python3
"""Self-test for verify_dataset. Stdlib only, no network; synthetic temp data only."""
import json, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
FAIL = []
def check(n, c):
    print(('PASS ' if c else 'FAIL ') + n)
    if not c: FAIL.append(n)
def cli(*args):
    return subprocess.run([sys.executable, str(HERE / 'verify_dataset.py'), *args], capture_output=True, text=True)
HEADER = 'issue_number,repro_id,category,checklist_item,status\n'
def csv_text(n, dup=False):
    rows = ['5799,R-%02d,Repro,item %d,missing' % (i, i) for i in range(1, n + 1)]
    if dup and rows: rows[-1] = rows[0].replace('item 1', 'item dup')
    return HEADER + '\n'.join(rows) + '\n'
def make(root, n=15, readme=True, text=None, dup=False):
    (root / 'data').mkdir(parents=True)
    (root / 'data' / 'herdr_5799_repro_checklist.csv').write_text(text if text is not None else csv_text(n, dup), encoding='utf-8')
    if readme: (root / 'README.md').write_text('# herdr-5799-repro-checklist\n\nDataset card.\n', encoding='utf-8')
def checks_by_name(r): return {c['name']: c['ok'] for c in r['checks']}
def main():
    import verify_dataset as vd
    with tempfile.TemporaryDirectory() as t:
        base = Path(t)
        good = base / 'good'; make(good)
        r = vd.verify(good); by = checks_by_name(r)
        check('15 rows live-ready', r['live_ready'] and r['row_count'] == 15 and all(by.values()))
        check('publish status not published', 'NOT PUBLISHED' in r['publish_status'] and 'http' not in r['publish_status'])
        check('markdown', 'Live-ready: True' in vd.render_markdown(r))
        short = base / 'short'; make(short, n=14)
        r = vd.verify(short); check('14 rows fails count only', not r['live_ready'] and not checks_by_name(r)['row_count'] and checks_by_name(r)['readme_present'])
        check('expect-rows override', vd.verify(short, expect_rows=14)['live_ready'])
        noread = base / 'noread'; make(noread, readme=False)
        r = vd.verify(noread); check('missing README fails', not r['live_ready'] and not checks_by_name(r)['readme_present'])
        badcol = base / 'badcol'; make(badcol, text='repro_id,category\nR-01,Repro\n')
        r = vd.verify(badcol); check('missing columns fails', not checks_by_name(r)['required_columns'])
        dupd = base / 'dup'; make(dupd, dup=True)
        r = vd.verify(dupd); check('duplicate id fails', not checks_by_name(r)['unique_repro_ids'])
        # ARTIFACTS update: creates, records status, and is idempotent
        vd.update_artifacts(good, vd.verify(good))
        art = (good / 'ARTIFACTS.md').read_text(encoding='utf-8')
        check('artifacts created live-ready', 'Live-ready: yes' in art and '15 data rows' in art and 'NOT PUBLISHED' in art)
        vd.update_artifacts(good, vd.verify(good))
        art2 = (good / 'ARTIFACTS.md').read_text(encoding='utf-8')
        check('artifacts idempotent', art2.count('BEGIN verification') == 1 and art2 == art)
        # CLI
        check('cli good exit0', cli(str(good)).returncode == 0)
        r = cli(str(short), '--json'); check('cli short exit1 json', r.returncode == 1 and json.loads(r.stdout)['row_count'] == 14)
        r = cli(str(noread), '--update-artifacts'); check('cli update exit1', r.returncode == 1 and 'Live-ready: no' in (noread / 'ARTIFACTS.md').read_text(encoding='utf-8'))
        check('cli missing root exit2', cli(str(base / 'nope')).returncode == 2)
    print('NOTE synthetic temp data only; real dataset folder and publish untested; no live URL claimed')
    print('--- %d failure(s) ---' % len(FAIL)); return 1 if FAIL else 0
if __name__ == '__main__':
    sys.exit(main())
