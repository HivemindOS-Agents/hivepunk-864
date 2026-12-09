#!/usr/bin/env python3
"""Offline self-test for publish_dataset.py. Synthetic 15-row folder, no network."""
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
        check('missing readme fails', pd.plan(noread)['ok'] is False)
        nodata = make(base, 'nodata', data=False)
        check('missing data fails', pd.plan(nodata)['ok'] is False)
        st, note = pd.fetch_status(res['url'], fetcher=lambda u: 200)
        check('fake 200 -> status 200', st == 200 and '200' in note)
        st, note = pd.fetch_status(res['url'], fetcher=lambda u: 404)
        check('fake 404 -> not published yet', st == 404 and 'not published yet' in note)
        def boom(u):
            raise urllib.error.URLError('no network')
        st, note = pd.fetch_status(res['url'], fetcher=boom)
        check('fetch error handled', st is None and 'fetch failed' in note)
        code, out = run_main([str(good)])
        check('cli dry-run exit0', code == 0 and 'Dry run' in out)
        code, out = run_main([str(good), '--json'])
        try:
            data = json.loads(out); check('cli json parses', data['ok'] is True)
        except (ValueError, KeyError): check('cli json parses', False)
        code, out = run_main([str(good), '--fetch-url'], fetcher=lambda u: 404)
        check('cli --fetch-url uses fetcher', code == 0 and '404' in out)
        check('cli failing folder exit1', run_main([str(noread)])[0] == 1)
        check('cli not-a-dir exit2', run_main([str(base / 'does-not-exist')])[0] == 2)
        check('cli bad name exit2', run_main([str(good), '--name', 'bad name!'])[0] == 2)
        check('dry-run still wrote nothing', snapshot(good) == before)
        v = pd.verify_checklist(good)
        check('verify good ok', v['ok'] is True and v['row_count'] == 15)
        check('verify required columns', v['columns'] == pd.REQUIRED_COLUMNS)
        check('verify does not write', snapshot(good) == before)
        code, out = run_main([str(good), '--verify-artifacts'])
        check('cli verify-artifacts exit0', code == 0 and 'Checklist verification: OK' in out)
        art = good / 'ARTIFACTS.md'
        check('ARTIFACTS.md written', art.is_file())
        atext = art.read_text(encoding='utf-8') if art.is_file() else ''
        check('ARTIFACTS records 15 rows', 'Rows: 15 (expected 15)' in atext)
        check('ARTIFACTS records columns', 'issue_number,repro_id,category,checklist_item,status' in atext)
        check('ARTIFACTS no live URL claimed', 'NOT PUBLISHED (no live URL fetched yet)' in atext)
        after = snapshot(good)
        check('verify left csv/readme unchanged', after['data/herdr_5799_repro_checklist.csv'] == before['data/herdr_5799_repro_checklist.csv'] and after['README.md'] == before['README.md'])
        short = make(base, 'short', rows=14)
        vs = pd.verify_checklist(short)
        check('verify 14 rows fails', vs['ok'] is False and vs['row_count'] == 14)
        code, out = run_main([str(short), '--verify-artifacts'])
        check('cli verify short exit1', code == 1 and 'FAILED' in out)
        code, out = run_main([str(good), '--verify-artifacts', '--json'])
        try:
            data = json.loads(out); check('cli verify json parses', data['verification']['ok'] is True)
        except (ValueError, KeyError): check('cli verify json parses', False)
        # --- new: fetched-live recording in ARTIFACTS.md (only on 2xx) ---
        code, out = run_main([str(good), '--verify-artifacts', '--fetch-url'], fetcher=lambda u: 200)
        check('cli verify+fetch200 exit0', code == 0 and 'FETCHED' in out)
        atext = (good / 'ARTIFACTS.md').read_text(encoding='utf-8')
        check('ARTIFACTS fetched records live url', 'Fetched live URL: https://huggingface.co/datasets/hivepunk-864-6951a40d/My-Dataset' in atext)
        check('ARTIFACTS fetched records HTTP 200', 'Fetched HTTP status: 200' in atext)
        check('ARTIFACTS fetched status line', 'Publish status: FETCHED' in atext and 'NOT PUBLISHED (no live URL fetched yet)' not in atext)
        code, out = run_main([str(good), '--verify-artifacts', '--fetch-url'], fetcher=lambda u: 404)
        check('cli verify+fetch404 exit0', code == 0)
        atext = (good / 'ARTIFACTS.md').read_text(encoding='utf-8')
        check('ARTIFACTS 404 stays NOT PUBLISHED', 'NOT PUBLISHED (no live URL fetched yet)' in atext and 'Fetched live URL' not in atext)
        check('ARTIFACTS 404 records fetch status', 'Fetched HTTP status: 404' in atext)
        def boom2(u):
            raise urllib.error.URLError('no network')
        code, out = run_main([str(good), '--verify-artifacts', '--fetch-url'], fetcher=boom2)
        atext = (good / 'ARTIFACTS.md').read_text(encoding='utf-8')
        check('ARTIFACTS fetch-error stays NOT PUBLISHED', code == 0 and 'NOT PUBLISHED (no live URL fetched yet)' in atext and 'Fetched live URL' not in atext)
        check('helper fetch_is_live', pd.fetch_is_live({'status': 200}) is True and pd.fetch_is_live({'status': 404}) is False and pd.fetch_is_live({'status': None}) is False and pd.fetch_is_live(None) is False)
        # --- --manifest publish packet (outside source folder) ---
        manifest_path = base / 'out' / 'herdr-5799-dataset-manifest.json'
        code, out = run_main([str(good), '--name', 'herdr-5799-dataset', '--verify-artifacts', '--fetch-url', '--manifest', str(manifest_path)], fetcher=lambda u: 404)
        check('cli manifest exit0', code == 0 and 'Wrote manifest' in out)
        check('manifest file written', manifest_path.is_file())
        try:
            m = json.loads(manifest_path.read_text(encoding='utf-8'))
        except ValueError:
            m = {}
            check('manifest json parses', False)
        check('manifest json parses', bool(m))
        check('manifest target repo', m.get('repo_id') == 'hivepunk-864-6951a40d/herdr-5799-dataset')
        check('manifest expected url', m.get('expected_url') == 'https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset')
        check('manifest 404 fetched_live_url None', m.get('fetched_live_url') is None)
        check('manifest as-is flag', m.get('publish_as_is') is True)
        check('manifest do-not-regenerate', m.get('do_not_regenerate') == ['data/herdr_5799_repro_checklist.csv', 'README.md'])
        check('manifest required columns', m.get('required_csv_columns') == pd.REQUIRED_COLUMNS)
        check('manifest expected rows 15', m.get('expected_csv_data_rows') == 15)
        mpaths = [f.get('path') for f in m.get('files', [])]
        check('manifest files exact', mpaths == ['README.md', 'data/herdr_5799_repro_checklist.csv'])
        mcsv = m.get('files', [{}])[1] if len(m.get('files', [])) > 1 else {}
        check('manifest csv 15 rows + sha', mcsv.get('csv_data_rows') == 15 and mcsv.get('sha256') == before['data/herdr_5799_repro_checklist.csv'])
        check('manifest verification ok 15', (m.get('verification') or {}).get('ok') is True and (m.get('verification') or {}).get('row_count') == 15)
        check('manifest fetch status recorded', m.get('url_status') == 404)
        check('manifest NOT PUBLISHED', 'NOT PUBLISHED' in str(m.get('publish_status', '')))
        check('manifest no upload action claim', 'host publish play' in str(m.get('action', '')))
        msnap = snapshot(good)
        check('manifest left csv/readme unchanged', msnap['data/herdr_5799_repro_checklist.csv'] == before['data/herdr_5799_repro_checklist.csv'] and msnap['README.md'] == before['README.md'])
        bm = pd.build_manifest(pd.plan(good, 'herdr-5799-dataset'))
        check('build_manifest unfetched url_status None', bm['url_status'] is None and 'do not claim' in bm['url_note'])
        # manifest with a fetched 2xx records FETCHED + fetched_live_url
        m2path = base / 'out2' / 'manifest200.json'
        code, out = run_main([str(good), '--name', 'herdr-5799-dataset', '--manifest', str(m2path)], fetcher=lambda u: 200)
        # note: no --fetch-url above, so still unfetched; do the fetched variant properly:
        code, out = run_main([str(good), '--name', 'herdr-5799-dataset', '--fetch-url', '--manifest', str(m2path)], fetcher=lambda u: 200)
        try:
            m2 = json.loads(m2path.read_text(encoding='utf-8'))
        except ValueError:
            m2 = {}
        check('manifest200 FETCHED', m2.get('url_status') == 200 and 'FETCHED' in str(m2.get('publish_status', '')))
        check('manifest200 fetched_live_url', m2.get('fetched_live_url') == 'https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset')
    print('NOTE synthetic temp data only; no network; no upload; no publish claimed')
    print('--- %d failure(s) ---' % len(FAIL))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
