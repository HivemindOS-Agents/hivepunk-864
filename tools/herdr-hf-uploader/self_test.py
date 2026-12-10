#!/usr/bin/env python3
'''Offline self-test for publish_gate.py: injected fake fetch, synthetic temp data.'''
import csv
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import publish_gate as pg  # noqa: E402

FAIL = []


def check(name, cond):
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond:
        FAIL.append(name)


def make(root, rows=15, columns=None, readme='# checklist\n'):
    (root / 'data').mkdir(parents=True)
    if readme is not None:
        (root / 'README.md').write_text(readme, encoding='utf-8')
    cols = columns or pg.COLUMNS
    with open(root / pg.CSV_REL, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for i in range(rows):
            w.writerow({c: 'v%d' % i for c in cols})


class Fake:
    def __init__(self, status):
        self.status = status
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        return self.status


def run(args, fetch=None):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = pg.main(args, fetch=fetch)
    return code, buf.getvalue()


def main():
    sentinel = 'hf_SENTINEL_NEVER_PRINT'
    os.environ['HF_TOKEN'] = sentinel
    url = 'https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset'
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        src = t / 'src'
        make(src)
        before = pg.sha256_file(src / pg.CSV_REL)
        fk = Fake(200)
        code, txt = run([str(src)], fetch=fk)
        check('dry run exit0', code == 0)
        check('dry run never fetches', fk.calls == [])
        check('dry run NOT PUBLISHED', 'NOT PUBLISHED' in txt and 'DRY RUN' in txt)
        check('dry run no live url', 'live_url=' not in txt)
        for status, label, want in ((404, '404', 3), (500, '500', 3),
                                    (None, 'network-error', 3), (200, '200', 0)):
            fk = Fake(status)
            out = t / 'o' / ('r-%s.json' % label)
            code, txt = run([str(src), '--fetch', '--out', str(out)], fetch=fk)
            rec = json.loads(out.read_text(encoding='utf-8'))
            check('%s exit%d' % (label, want), code == want)
            check('%s one fetch of expected url' % label, fk.calls == [url])
            check('%s status recorded' % label, rec['http_status'] == status)
            if status == 200:
                check('200 records live url', rec['fetched_live_url'] == url
                      and rec['publish_status'].startswith('PUBLISHED'))
            else:
                check('%s stays NOT PUBLISHED' % label, rec['fetched_live_url'] is None
                      and rec['publish_status'] == pg.NOT_PUBLISHED)
            check('%s token never in record' % label,
                  sentinel not in out.read_text(encoding='utf-8'))
            check('%s token never printed' % label, sentinel not in txt)
        bad = t / 'bad'
        make(bad, rows=14)
        fk = Fake(200)
        code, txt = run([str(bad), '--fetch'], fetch=fk)
        check('bad folder exit1', code == 1)
        check('bad folder no fetch made', fk.calls == [])
        check('bad folder no live url', 'live_url=' not in txt)
        code, txt = run([str(src), '--out', str(src / 'r.json')])
        check('inside-source out refused exit2', code == 2 and not (src / 'r.json').exists())
        code, txt = run([str(t / 'nope'), '--out', str(t / 'x.json')])
        check('missing folder exit2', code == 2)
        code, txt = run([str(src), '--name', 'bad name', '--out', str(t / 'y.json')])
        check('bad name exit2', code == 2)
        for label, kw in (('wrong-columns', {'columns': ['a', 'b']}),
                          ('missing-readme', {'readme': None}),
                          ('empty-readme', {'readme': ''})):
            d = t / ('x-' + label)
            make(d, **kw)
            rec = pg.describe(d)
            check('rejects %s' % label, rec['verification_ok'] is False
                  and bool(rec['verification_failures']))
        check('source csv unchanged', pg.sha256_file(src / pg.CSV_REL) == before)
        check('source readme unchanged',
              (src / 'README.md').read_text(encoding='utf-8') == '# checklist\n')
        check('record says no upload action',
              pg.describe(src)['upload_action'].startswith('none'))
        check('unfetched record has no url',
              pg.describe(src)['fetched_live_url'] is None
              and pg.describe(src)['http_status'] is None)
    print('NOTE synthetic temp data only; fake fetch injected; no network; no upload; no publish claimed')
    print('NOTE the real host publish and a real fetched HTTP status are untested here')
    print('--- %d failure(s) ---' % len(FAIL))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
