#!/usr/bin/env python3
"""Dry-run planner for publishing a tool folder as a small dataset. UNTESTED until the runner runs self_test.py.

WHAT IT DOES (stdlib only):
  1. Checks TOOL_FOLDER has a non-empty data/ directory (at least one file)
     and a non-empty README.md.
  2. Lists the exact files that would be handed to the host's 'Publish a small
     open dataset' play, AS-IS: README.md plus every file under data/, with
     size and sha256, and a data-row count for each .csv. Nothing is
     regenerated, edited or written.
  3. Prints the dataset URL it expects, under the owner's own account only.
  4. Optional --fetch-url: one read-only GET of that URL, prints the HTTP
     status. 404 means 'not published yet'. This is the only network use.

WHAT IT DOES NOT DO
  No upload, no token handling, no Hugging Face CLI. Publishing is done only
  by the host's publish play. This tool never claims a publish.

USAGE
  python3 publish_dataset.py TOOL_FOLDER
  python3 publish_dataset.py TOOL_FOLDER --name my-dataset --json
  python3 publish_dataset.py TOOL_FOLDER --fetch-url

EXIT CODES
  0 = checks pass (dry run listed; with --fetch-url the fetch also ran)
  1 = a check failed (data/ or README.md missing/empty)
  2 = bad arguments / not a directory / bad name
"""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

OWNER = 'hivepunk-864-6951a40d'
NOT_PUBLISHED = 'Publish status: NOT PUBLISHED by this tool (publishing is done only by the host publish play)'
NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')


def default_name(folder):
    n = re.sub(r'[^A-Za-z0-9._-]+', '-', Path(folder).resolve().name).strip('-._')
    return n or 'dataset'


def dataset_url(name):
    return 'https://huggingface.co/datasets/%s/%s' % (OWNER, name)


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def csv_rows(path):
    try:
        text = Path(path).read_text(encoding='utf-8')
        return len(list(csv.DictReader(io.StringIO(text, newline=''))))
    except (OSError, UnicodeDecodeError, csv.Error):
        return None


def plan(folder, name=None):
    root = Path(folder)
    name = name or default_name(root)
    checks = []
    files = []
    readme = root / 'README.md'
    ok_readme = readme.is_file() and readme.stat().st_size > 0
    checks.append({'name': 'readme_present', 'ok': ok_readme,
                   'detail': 'README.md present and non-empty' if ok_readme else 'README.md missing or empty'})
    data = root / 'data'
    data_files = sorted(p for p in data.rglob('*') if p.is_file()) if data.is_dir() else []
    ok_data = len(data_files) > 0
    checks.append({'name': 'data_present', 'ok': ok_data,
                   'detail': '%d file(s) under data/' % len(data_files) if ok_data
                   else 'data/ missing or has no files'})
    if ok_readme:
        files.append(readme)
    files.extend(data_files)
    listing = []
    for p in files:
        rel = p.relative_to(root).as_posix()
        entry = {'path': rel, 'bytes': p.stat().st_size, 'sha256': sha256_of(p)}
        if p.suffix.lower() == '.csv':
            entry['csv_data_rows'] = csv_rows(p)
        listing.append(entry)
    return {'folder': str(root), 'name': name, 'repo_id': '%s/%s' % (OWNER, name),
            'url': dataset_url(name), 'mode': 'dry-run (nothing uploaded, nothing written)',
            'checks': checks, 'would_upload_as_is': listing,
            'ok': all(c['ok'] for c in checks), 'publish_status': NOT_PUBLISHED}


def default_fetcher(url, timeout=15):
    req = urllib.request.Request(url, method='GET', headers={'User-Agent': 'hivepunk-864-check'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status


def fetch_status(url, fetcher=None):
    """Return (status_or_None, note). fetcher(url) returns an int or raises."""
    fetcher = fetcher or default_fetcher
    try:
        code = int(fetcher(url))
    except urllib.error.HTTPError as e:
        code = int(e.code)
    except (urllib.error.URLError, OSError, ValueError) as e:
        return None, 'fetch failed: %s' % e
    if code == 404:
        return code, 'HTTP 404: not published yet (or not visible)'
    if 200 <= code < 300:
        return code, 'HTTP %d: URL answers' % code
    return code, 'HTTP %d' % code


def render(result):
    lines = ['# Dry run: %s' % result['repo_id'], '', 'Folder: %s' % result['folder'],
             'Expected URL: %s' % result['url'], 'Mode: %s' % result['mode'], '']
    for c in result['checks']:
        lines.append('- [%s] %s: %s' % ('x' if c['ok'] else ' ', c['name'], c['detail']))
    lines += ['', 'Files that would be uploaded as-is:']
    for f in result['would_upload_as_is']:
        extra = (' rows=%s' % f['csv_data_rows']) if 'csv_data_rows' in f else ''
        lines.append('- %s (%d bytes, sha256 %s%s)' % (f['path'], f['bytes'], f['sha256'][:12], extra))
    if not result['would_upload_as_is']:
        lines.append('- (none)')
    if 'fetch' in result:
        lines += ['', 'URL fetch: status=%s; %s' % (result['fetch']['status'], result['fetch']['note'])]
    lines += ['', result['publish_status'], '']
    return '\n'.join(lines)


def main(argv=None, fetcher=None):
    p = argparse.ArgumentParser(description='Dry-run planner for a dataset folder (no upload).')
    p.add_argument('folder')
    p.add_argument('--name', default=None, help='dataset name under the owner account')
    p.add_argument('--fetch-url', action='store_true', help='GET the dataset URL and print the HTTP status')
    p.add_argument('--json', action='store_true')
    a = p.parse_args(argv)
    if not Path(a.folder).is_dir():
        sys.stderr.write('publish_dataset: not a directory: %s\n' % a.folder)
        return 2
    name = a.name or default_name(a.folder)
    if not NAME_RE.match(name):
        sys.stderr.write('publish_dataset: bad dataset name: %r\n' % name)
        return 2
    result = plan(a.folder, name)
    if a.fetch_url:
        status, note = fetch_status(result['url'], fetcher)
        result['fetch'] = {'status': status, 'note': note}
    sys.stdout.write(json.dumps(result, indent=2) + '\n' if a.json else render(result))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
