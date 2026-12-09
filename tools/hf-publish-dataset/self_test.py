#!/usr/bin/env python3
"""Offline self-test for publish_dataset.py. Synthetic 15-row folder, no network.

Builds temp folders only; reads/writes nothing outside a temp dir; no upload.
Exits 0 only when every check passes.
"""
import hashlib
import io
import json
import sys
import tempfile
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import publish_dataset as pd  # noqa: E402

FAIL = []


def check(name, cond):
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond:
        FAIL.append(name)


HEADER = 'issue_number,repro_id,category,checklist_item,status\n'


def make(base, name, rows=15, readme=True, data=True):
    root = base / name
    root.mkdir(parents=True)
    if data:
        (root / 'data').mkdir()
        body = ''.join('5799,R-%02d,Repro,item %d,missing\n' % (i, i) for i in range(1, rows + 1))
        (root / 'data' / 'herdr_5799_repro_checklist.csv').write_text(HEADER + body, encoding='utf-8')
    if readme:
        (root / 'README.md').write_text('# synthetic dataset card\n', encoding='utf-8')
    return root


def snapshot(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file()}


def run_main(args, fetcher=None):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = pd.main(args, fetcher=fetcher)
    return code, buf.getvalue()


def main():
    with tempfile.TemporaryDirectory() as t:
        base = Path(t)
        good = make(base, 'My Dataset')
        before = snapshot(good)

        res = pd.plan(good)
        paths = [f['path'] for f in res['would_upload_as_is']]
        check('plan ok', res['ok'] is True)
        check('lists README and csv only', paths == ['README.md', 'data/herdr_5799_repro_checklist.csv'])
        csvf = res['would_upload_as_is'][1]
        check('csv has 15 data rows', csvf.get('csv_data_rows') == 15)
        check('sha256 matches file', csvf['sha256'] == before['data/herdr_5799_repro_checklist.csv'])
        check('name sanitised', res['name'] == 'My-Dataset')
        check('repo under own account', res['repo_id'].startswith('hivepunk-864-6951a40d/'))
        check('url expected', res['url'] == 'https://huggingface.co/datasets/hivepunk-864-6951a40d/My-Dataset')
        check('mode is dry-run', 'dry-run' in res['mode'])
        check('never claims published', 'NOT PUBLISHED' in res['publish_status'])
        check('plan writes nothing', snapshot(good) == before and not (good / 'ARTIFACTS.md').exists())

        noread = make(base, 'noread', readme=False)
        res2 = pd.plan(noread)
        check('missing readme fails', res2['ok'] is False)
        check('readme check named', any(c['name'] == 'readme_present' and not c['ok'] for c in res2['checks']))

        nodata = make(base, 'nodata', data=False)
        res3 = pd.plan(nodata)
        check('missing data fails', res3['ok'] is False)
        check('data check named', any(c['name'] == 'data_present' and not c['ok'] for c in res3['checks']))

        st, note = pd.fetch_status(res['url'], fetcher=lambda u: 200)
        check('fake 200 -> status 200', st == 200 and '200' in note)
        st, note = pd.fetch_status(res['url'], fetcher=lambda u: 404)
        check('fake 404 -> not published yet', st == 404 and 'not published yet' in note)

        def boom(u):
            raise urllib.error.URLError('no network')

        st, note = pd.fetch_status(res['url'], fetcher=boom)
        check('fetch error handled', st is None and 'fetch failed' in note)

        code, out = run_main([str(good)])
        check('cli dry-run exit0', code == 0)
        check('cli prints dry run', 'Dry run' in out and 'would be uploaded as-is' in out)
        code, out = run_main([str(good), '--json'])
        try:
            data = json.loads(out)
            check('cli json parses', data['ok'] is True and data['mode'].startswith('dry-run'))
        except (ValueError, KeyError) as e:
            check('cli json parses (%s)' % e, False)
        code, out = run_main([str(good), '--fetch-url'], fetcher=lambda u: 404)
        check('cli --fetch-url uses fetcher', code == 0 and '404' in out)
        code, out = run_main([str(noread)])
        check('cli failing folder exit1', code == 1)
        code, out = run_main([str(base / 'does-not-exist')])
        check('cli not-a-dir exit2', code == 2)
        code, out = run_main([str(good), '--name', 'bad name!'])
        check('cli bad name exit2', code == 2)
        check('dry-run still wrote nothing', snapshot(good) == before)

        # --- new: --verify-artifacts on synthetic folders ---
        v = pd.verify_checklist(good)
        check('verify good ok', v['ok'] is True)
        check('verify 15 rows', v['row_count'] == 15 and v['expected_rows'] == 15)
        check('verify required columns', v['columns'] == pd.REQUIRED_COLUMNS)
        check('verify does not write', snapshot(good) == before)

        code, out = run_main([str(good), '--verify-artifacts'])
        check('cli verify-artifacts exit0', code == 0)
        check('cli verify printed', 'Checklist verification: OK' in out and 'row_count' in out)
        art = (good / 'ARTIFACTS.md')
        check('ARTIFACTS.md written', art.is_file())
        atext = art.read_text(encoding='utf-8') if art.is_file() else ''
        check('ARTIFACTS records 15 rows', 'Rows: 15 (expected 15)' in atext)
        check('ARTIFACTS records columns', 'issue_number,repro_id,category,checklist_item,status' in atext)
        check('ARTIFACTS readme check', 'readme_present' in atext)
        check('ARTIFACTS no live URL claimed', 'NOT PUBLISHED (no live URL fetched yet)' in atext)
        after = snapshot(good)
        check('verify left csv/readme unchanged',
              after['data/herdr_5799_repro_checklist.csv'] == before['data/herdr_5799_repro_checklist.csv']
              and after['README.md'] == before['README.md'])

        short = make(base, 'short', rows=14)
        vs = pd.verify_checklist(short)
        check('verify 14 rows fails', vs['ok'] is False and vs['row_count'] == 14)
        check('verify row_count check named', any(c['name'] == 'row_count' and not c['ok'] for c in vs['checks']))
        code, out = run_main([str(short), '--verify-artifacts'])
        check('cli verify short exit1', code == 1 and 'FAILED' in out)
        stext = (short / 'ARTIFACTS.md').read_text(encoding='utf-8')
        check('short ARTIFACTS records failure', 'Rows: 14 (expected 15)' in stext and 'NOT PUBLISHED' in stext)

        code, out = run_main([str(good), '--verify-artifacts', '--json'])
        try:
            data = json.loads(out)
            check('cli verify json parses', data['verification']['ok'] is True and data['verification']['row_count'] == 15)
        except (ValueError, KeyError) as e:
            check('cli verify json parses (%s)' % e, False)

    print('NOTE synthetic temp data only; no network; no upload; no publish claimed')
    print('--- %d failure(s) ---' % len(FAIL))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
