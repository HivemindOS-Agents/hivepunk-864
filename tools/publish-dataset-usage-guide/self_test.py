#!/usr/bin/env python3
"""Offline self-test: USAGE checks plus build_packet/real_run on synthetic temp data.

If the sibling tools/herdr-5799-repro-checklist/ folder is present (full-repo
run), also runs real_run.read-only against it with packet output in this
folder. In the isolated self-test runner that sibling is absent; that is
reported as skipped, never as a real verification.
"""
import csv
import hashlib
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_packet as bp  # noqa: E402
import check_usage as cu  # noqa: E402
import real_run as rr  # noqa: E402

FAIL = []


def check(name, cond):
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond:
        FAIL.append(name)


def run(mod_main, args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = mod_main(args)
    return code, buf.getvalue()


def make_dataset(root, rows=15, columns=None, readme='# Checklist\n'):
    columns = columns or bp.COLUMNS
    (root / 'data').mkdir(parents=True)
    if readme is not None:
        (root / 'README.md').write_text(readme, encoding='utf-8')
    with open(root / bp.CSV_REL, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        for i in range(rows):
            row = {c: ('5799' if c == 'issue_number' else 'r%d' % i if c == 'repro_id'
                       else 'cat' if c == 'category' else 'item %d' % i if c == 'checklist_item'
                       else 'pending') for c in columns}
            w.writerow(row)


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    usage = HERE / 'USAGE.md'
    check('USAGE.md exists', usage.is_file())
    text = usage.read_text(encoding='utf-8') if usage.is_file() else ''
    for flag in ('--verify-artifacts', '--manifest', '--fetch-url'):
        check('USAGE.md mentions %s' % flag, flag in text)
    check('USAGE.md under 4000 chars', 0 < len(text) < 4000)
    check('USAGE.md HTTP 2xx rule', 'HTTP 2xx' in text and 'only after' in text)
    check('USAGE.md untested live upload', 'live upload is untested' in text)
    check('USAGE.md untested closed-folder run', 'real closed-folder run is untested' in text)
    check('check_usage passes on USAGE.md', cu.check_usage(usage) == [])
    with tempfile.TemporaryDirectory() as t:
        bad = Path(t) / 'USAGE.md'
        bad.write_text('# nothing here\n', encoding='utf-8')
        check('synthetic bad usage fails', len(cu.check_usage(bad)) >= 3)
        src = Path(t) / 'src'
        make_dataset(src)
        before = {p.relative_to(src).as_posix(): digest(p) for p in src.rglob('*') if p.is_file()}
        out = Path(t) / 'outside' / 'packet.json'
        code, txt = run(bp.main, [str(src), '--out', str(out)])
        check('packet cli exit0', code == 0 and 'PASS' in txt)
        packet = json.loads(out.read_text(encoding='utf-8'))
        check('packet repo_id', packet['repo_id'] == 'hivepunk-864-6951a40d/herdr-5799-dataset')
        check('packet NOT PUBLISHED', packet['publish_status'].startswith('NOT PUBLISHED'))
        check('packet no fetched url', packet['fetched_live_url'] is None and packet['url_status'] is None)
        check('packet verification ok', packet['verification_ok'] is True and packet['verification_failures'] == [])
        check('packet do_not_regenerate', packet['do_not_regenerate'] == [bp.CSV_REL, 'README.md'])
        csv_entry = [f for f in packet['files'] if f['path'] == bp.CSV_REL]
        check('packet csv 15 rows', bool(csv_entry) and csv_entry[0]['csv_data_rows'] == 15)
        check('packet csv sha matches', bool(csv_entry) and csv_entry[0]['sha256'] == before[bp.CSV_REL])
        after = {p.relative_to(src).as_posix(): digest(p) for p in src.rglob('*') if p.is_file()}
        check('source unchanged read-only', before == after)
        check('build_packet direct ok', bp.build_packet(src)['verification_ok'] is True)
        code, txt = run(bp.main, [str(src), '--out', str(src / 'packet.json')])
        check('inside-folder out refused exit2', code == 2 and not (src / 'packet.json').exists())
        for label, kwargs in (('wrong rows', {'rows': 14}),
                              ('wrong columns', {'columns': ['a', 'b']}),
                              ('missing readme', {'readme': None})):
            d = Path(t) / ('bad-' + label.replace(' ', '-'))
            make_dataset(d, **kwargs)
            o = Path(t) / ('o-' + label.replace(' ', '-') + '.json')
            code, txt = run(bp.main, [str(d), '--out', str(o)])
            check('rejects %s exit1 no packet' % label, code == 1 and 'FAIL' in txt and not o.exists())
        code, txt = run(bp.main, [str(Path(t) / 'nope'), '--out', str(Path(t) / 'x.json')])
        check('missing folder exit2', code == 2)
        # --- real_run.py on synthetic data (same code path as the real run) ---
        rout = Path(t) / 'real' / 'real_run_packet.json'
        code, rpacket, rfail = rr.run_real_check(src, rout)
        check('real_run synthetic exit0', code == 0 and rfail == [] and rout.is_file())
        check('real_run synthetic NOT PUBLISHED no url', bool(rpacket) and rpacket['publish_status'].startswith('NOT PUBLISHED') and rpacket['fetched_live_url'] is None)
        check('real_run synthetic source unchanged', bool(rpacket) and rpacket['source_unchanged'] is True and rpacket['snapshot_before'] == rpacket['snapshot_after'])
        check('real_run synthetic hashes recorded', bool(rpacket) and rpacket['snapshot_before'][bp.CSV_REL]['sha256'] == before[bp.CSV_REL] and rpacket['snapshot_before'][bp.CSV_REL]['bytes'] > 0)
        code2, _, _ = rr.run_real_check(src, src / 'packet.json')
        check('real_run inside-source out refused exit2', code2 == 2)
        code3, _, _ = rr.run_real_check(Path(t) / 'nope', Path(t) / 'y.json')
        check('real_run missing source exit2', code3 == 2)
    # --- real sibling folder, only in a full-repo run ---
    sibling = HERE.parent / 'herdr-5799-repro-checklist'
    if sibling.is_dir():
        before_real = rr.snapshot(sibling)
        rout = HERE / 'real_run_packet.json'
        code, rpacket, rfail = rr.run_real_check(sibling, rout)
        check('real sibling verification ok', code == 0 and rpacket is not None and rpacket['verification_ok'] is True)
        check('real sibling NOT PUBLISHED no live url', bool(rpacket) and rpacket['publish_status'].startswith('NOT PUBLISHED') and rpacket['fetched_live_url'] is None)
        check('real sibling unchanged', before_real == rr.snapshot(sibling))
        if rpacket:
            for entry in rpacket['files']:
                print('REAL as-is %s bytes=%d sha256=%s' % (entry['path'], entry['bytes'], entry['sha256']))
    else:
        print('NOTE real sibling absent in isolated runner; real closed-folder run NOT confirmed here, skipped (not counted as real verification)')
    print('NOTE synthetic temp data only unless REAL lines above; no network; no upload; no publish or live URL claimed')
    print('--- %d failure(s) ---' % len(FAIL))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
