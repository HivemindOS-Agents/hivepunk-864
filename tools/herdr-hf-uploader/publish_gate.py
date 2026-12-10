#!/usr/bin/env python3
'''Publish gate for the herdr-5799-dataset folder. Stdlib only.

Default is a dry run: verify the folder as-is (never regenerated or edited),
print sha256/bytes and the expected dataset URL. No network.

With --fetch it makes ONE GET of the expected dataset page (after the host
publish play has run) and records the HTTP status. Only a 2xx counts as
published; 404, 5xx or a network error stays NOT PUBLISHED.

This tool uploads nothing and reads no token or credential.
'''
import argparse
import csv
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

OWNER = 'hivepunk-864-6951a40d'
DEFAULT_NAME = 'herdr-5799-dataset'
CSV_REL = 'data/herdr_5799_repro_checklist.csv'
COLUMNS = ['issue_number', 'repro_id', 'category', 'checklist_item', 'status']
EXPECTED_ROWS = 15
NOT_PUBLISHED = 'NOT PUBLISHED (no 2xx fetched)'
NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def verify(root):
    failures = []
    readme = root / 'README.md'
    if not readme.is_file() or readme.stat().st_size == 0:
        failures.append('README.md missing or empty')
    csv_path = root / CSV_REL
    columns = None
    rows = None
    if not csv_path.is_file():
        failures.append('missing ' + CSV_REL)
    else:
        try:
            with open(csv_path, newline='', encoding='utf-8') as f:
                r = csv.DictReader(f)
                columns = r.fieldnames
                rows = len(list(r))
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            failures.append('CSV unreadable: %s' % exc)
        if columns != COLUMNS:
            failures.append('columns mismatch: %s' % (','.join(columns) if columns else 'none'))
        if rows != EXPECTED_ROWS:
            failures.append('row count %s expected %s' % (rows, EXPECTED_ROWS))
    return failures


def describe(root, name=DEFAULT_NAME):
    root = Path(root)
    files = []
    paths = [root / 'README.md']
    if (root / 'data').is_dir():
        paths += sorted(p for p in (root / 'data').rglob('*') if p.is_file())
    for p in paths:
        if p.is_file():
            files.append({'path': p.relative_to(root).as_posix(),
                          'bytes': p.stat().st_size, 'sha256': sha256_file(p)})
    failures = verify(root)
    return {
        'repo_id': '%s/%s' % (OWNER, name),
        'expected_url': 'https://huggingface.co/datasets/%s/%s' % (OWNER, name),
        'files': files,
        'verification_failures': failures,
        'verification_ok': not failures,
        'http_status': None,
        'fetched_live_url': None,
        'publish_status': NOT_PUBLISHED,
        'upload_action': 'none (host publish play only)',
    }


def default_fetch(url):
    '''One GET; returns the HTTP status int, or None on a network error.'''
    req = urllib.request.Request(url, headers={'User-Agent': 'herdr-publish-gate/1'})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, OSError, ValueError):
        return None


def apply_fetch(record, status):
    '''Apply an externally observed status. Only 2xx records a live URL.'''
    rec = dict(record)
    rec['http_status'] = status
    if isinstance(status, int) and 200 <= status < 300:
        rec['fetched_live_url'] = rec['expected_url']
        rec['publish_status'] = 'PUBLISHED (fetched HTTP %d)' % status
    else:
        rec['fetched_live_url'] = None
        rec['publish_status'] = NOT_PUBLISHED
    return rec


def main(argv=None, fetch=None):
    ap = argparse.ArgumentParser(description='Publish gate (dry run by default).')
    ap.add_argument('folder')
    ap.add_argument('--name', default=DEFAULT_NAME)
    ap.add_argument('--fetch', action='store_true',
                    help='GET the expected dataset page once and record the status')
    ap.add_argument('--out', help='write the JSON record here (outside the source folder)')
    a = ap.parse_args(argv)
    root = Path(a.folder)
    if not root.is_dir():
        print('FAIL not a directory: %s' % root)
        return 2
    if not NAME_RE.match(a.name):
        print('FAIL bad dataset name: %r' % a.name)
        return 2
    out = None
    if a.out:
        out = Path(a.out).resolve()
        rr = root.resolve()
        if out == rr or rr in out.parents:
            print('FAIL --out must be outside the source folder')
            return 2
    rec = describe(root, a.name)
    if rec['verification_failures']:
        for f in rec['verification_failures']:
            print('FAIL ' + f)
        return 1
    print('PASS folder verified as-is (README.md, CSV %d rows)' % EXPECTED_ROWS)
    for f in rec['files']:
        print('file %s bytes=%d sha256=%s' % (f['path'], f['bytes'], f['sha256']))
    print('repo_id=%s' % rec['repo_id'])
    code = 0
    if a.fetch:
        status = (fetch or default_fetch)(rec['expected_url'])
        rec = apply_fetch(rec, status)
        print('http_status=%s' % rec['http_status'])
        if rec['fetched_live_url']:
            print('live_url=%s' % rec['fetched_live_url'])
        else:
            code = 3
    else:
        print('DRY RUN: no network, nothing fetched')
        print('expected_url=%s' % rec['expected_url'])
    print('publish_status=%s' % rec['publish_status'])
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rec, indent=2) + '\n', encoding='utf-8')
        print('record written: %s' % out)
    return code


if __name__ == '__main__':
    sys.exit(main())
