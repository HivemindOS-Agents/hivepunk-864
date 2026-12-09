#!/usr/bin/env python3
"""Dry-run planner for publishing a tool folder as a small dataset.

WHAT IT DOES (stdlib only):
  1. Checks TOOL_FOLDER has a non-empty data/ directory and a non-empty
     README.md.
  2. Lists the exact files that would be handed to the host's 'Publish a
     small open dataset' play, AS-IS, with size and sha256, and a data-row
     count for each .csv. Nothing is regenerated or edited.
  3. Prints the expected dataset URL under the owner's own account only.
  4. Optional --fetch-url: one read-only GET of that URL, HTTP status.
  5. Optional --verify-artifacts: verify data/herdr_5799_repro_checklist.csv
     (required columns, exactly 15 data rows) and README.md, then write
     ARTIFACTS.md in TOOL_FOLDER recording the result. The CSV/README are
     read only, never rewritten. ARTIFACTS.md records a live URL only when
     the same run also used --fetch-url and got HTTP 2xx; otherwise it
     records NOT PUBLISHED (no live URL claimed).
  6. Optional --manifest PATH: write a JSON publish packet to PATH (choose a
     path OUTSIDE TOOL_FOLDER) naming the exact target repo, the as-is file
     list with hashes, any verification/fetch results, and the host-play
     instruction. This tool itself uploads nothing.

WHAT IT DOES NOT DO
  No upload, no token handling, no Hugging Face CLI. Publishing is done only
  by the host's publish play.

USAGE
  python3 publish_dataset.py TOOL_FOLDER
  python3 publish_dataset.py TOOL_FOLDER --name herdr-5799-dataset --json
  python3 publish_dataset.py TOOL_FOLDER --fetch-url
  python3 publish_dataset.py TOOL_FOLDER --verify-artifacts
  python3 publish_dataset.py TOOL_FOLDER --name herdr-5799-dataset --verify-artifacts --fetch-url --manifest manifest.json

EXIT CODES
  0 = checks pass (and, with --verify-artifacts, verification passes)
  1 = a check failed (data/, README.md, columns, or row count)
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
HERDR_DATASET = 'herdr-5799-dataset'
NOT_PUBLISHED = 'Publish status: NOT PUBLISHED by this tool (publishing is done only by the host publish play)'
NOT_PUBLISHED_ARTIFACTS = 'Publish status: NOT PUBLISHED (no live URL fetched yet)'
NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
REQUIRED_COLUMNS = ['issue_number', 'repro_id', 'category', 'checklist_item', 'status']
EXPECTED_ROWS = 15
CHECKLIST_CSV = 'data/herdr_5799_repro_checklist.csv'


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


def verify_checklist(folder, expected_rows=EXPECTED_ROWS):
    root = Path(folder)
    checks = []
    csv_path = root / CHECKLIST_CSV
    row_count = None
    columns = None
    if csv_path.is_file():
        try:
            with open(csv_path, newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                columns = reader.fieldnames
                rows = list(reader)
            row_count = len(rows)
        except (OSError, UnicodeDecodeError, csv.Error) as e:
            checks.append({'name': 'csv_readable', 'ok': False, 'detail': str(e)})
    checks.append({'name': 'csv_present', 'ok': csv_path.is_file(),
                   'detail': 'present' if csv_path.is_file() else 'missing: ' + CHECKLIST_CSV})
    ok_cols = columns == REQUIRED_COLUMNS
    checks.append({'name': 'required_columns', 'ok': ok_cols,
                   'detail': 'columns=%s' % (','.join(columns) if columns else 'none')})
    checks.append({'name': 'row_count', 'ok': row_count == expected_rows,
                   'detail': 'rows=%s expected=%d' % (row_count, expected_rows)})
    readme = root / 'README.md'
    ok_readme = readme.is_file() and readme.stat().st_size > 0
    checks.append({'name': 'readme_present', 'ok': ok_readme,
                   'detail': 'README.md present and non-empty' if ok_readme else 'README.md missing or empty'})
    return {'folder': str(root), 'csv': CHECKLIST_CSV, 'columns': columns,
            'row_count': row_count, 'expected_rows': expected_rows,
            'checks': checks, 'ok': all(c['ok'] for c in checks),
            'publish_status': NOT_PUBLISHED_ARTIFACTS}


def fetch_is_live(fetch):
    return bool(fetch) and isinstance(fetch.get('status'), int) and 200 <= fetch['status'] < 300


def artifacts_publish_status(fetch=None):
    if fetch_is_live(fetch):
        return ('Publish status: FETCHED (live URL answered HTTP %d; fetched by --fetch-url in this run)' % fetch['status'])
    return NOT_PUBLISHED_ARTIFACTS


def write_artifacts(folder, verify, fetch=None):
    lines = ['# Artifacts', '',
             '## Checklist verification: %s' % ('OK' if verify['ok'] else 'FAILED'), '',
             '- CSV: `%s`' % verify['csv'],
             '- Rows: %s (expected %s)' % (verify['row_count'], verify['expected_rows']),
             '- Columns: %s' % (','.join(verify['columns']) if verify['columns'] else 'none'),
             '- Required columns: %s' % ','.join(REQUIRED_COLUMNS), '']
    for c in verify['checks']:
        lines.append('- [%s] %s: %s' % ('x' if c['ok'] else ' ', c['name'], c['detail']))
    lines.append('')
    if fetch_is_live(fetch):
        lines += ['- Fetched live URL: %s' % fetch.get('url', ''),
                  '- Fetched HTTP status: %s' % fetch['status'],
                  '- Fetch note: %s' % fetch.get('note', '')]
    elif fetch:
        lines += ['- Fetched URL attempted: %s' % fetch.get('url', ''),
                  '- Fetched HTTP status: %s' % fetch.get('status'),
                  '- Fetch note: %s' % fetch.get('note', ''),
                  'No live URL is claimed; the fetch did not answer HTTP 2xx.']
    else:
        lines.append('No live URL is claimed; none was fetched by this verification.')
    lines += ['', artifacts_publish_status(fetch), '']
    path = Path(folder) / 'ARTIFACTS.md'
    path.write_text('\n'.join(lines), encoding='utf-8')
    return path


def build_manifest(result):
    """Publish packet for the host publish play. Never claims a live URL unless fetched 2xx."""
    fetch = result.get('fetch')
    live = fetch_is_live(fetch)
    status_line = ('FETCHED (live URL answered HTTP %d in this run)' % fetch['status']) if live else 'NOT PUBLISHED (no live URL fetched/confirmed by this manifest)'
    return {
        'action': 'Publish a small open dataset via the host publish play (this tool does not upload)',
        'dataset_title': result['name'],
        'repo_id': result['repo_id'],
        'owner': OWNER,
        'expected_url': result['url'],
        'fetched_live_url': result['url'] if live else None,
        'url_status': fetch['status'] if fetch else None,
        'url_note': fetch['note'] if fetch else 'not fetched by this run; do not claim a live URL until fetched',
        'source_folder': result['folder'],
        'publish_as_is': True,
        'do_not_regenerate': [CHECKLIST_CSV, 'README.md'],
        'required_csv_columns': REQUIRED_COLUMNS,
        'expected_csv_data_rows': EXPECTED_ROWS,
        'files': result['would_upload_as_is'],
        'checks': result['checks'],
        'verification': result.get('verification'),
        'publish_status': status_line,
        'note': 'Re-running the host publish play with the same title updates the dataset in place. Publish only under %s.' % OWNER,
    }


def write_manifest(path, result):
    p = Path(path)
    if p.parent and str(p.parent) != '':
        p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(build_manifest(result), indent=2) + '\n', encoding='utf-8')
    return p


def default_fetcher(url, timeout=15):
    req = urllib.request.Request(url, method='GET', headers={'User-Agent': 'hivepunk-864-check'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status


def fetch_status(url, fetcher=None):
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
    if 'verification' in result:
        v = result['verification']
        lines += ['', 'Checklist verification: %s (rows=%s expected=%s, columns=%s)' % (
            'OK' if v['ok'] else 'FAILED', v['row_count'], v['expected_rows'],
            ','.join(v['columns']) if v['columns'] else 'none')]
        for c in v['checks']:
            lines.append('- [%s] %s: %s' % ('x' if c['ok'] else ' ', c['name'], c['detail']))
        if 'artifacts' in result:
            lines.append('Wrote %s' % result['artifacts'])
        lines.append(v['publish_status'])
    if 'manifest' in result:
        lines += ['', 'Wrote manifest %s' % result['manifest'], 'Manifest target: %s (%s)' % (result['repo_id'], result.get('manifest_publish_status', 'see manifest'))]
    lines += ['', result['publish_status'], '']
    return '\n'.join(lines)


def main(argv=None, fetcher=None):
    p = argparse.ArgumentParser(description='Dry-run planner for a dataset folder (no upload).')
    p.add_argument('folder')
    p.add_argument('--name', default=None, help='dataset name under the owner account')
    p.add_argument('--fetch-url', action='store_true', help='GET the dataset URL and print the HTTP status')
    p.add_argument('--verify-artifacts', action='store_true',
                   help='check the 15-row checklist CSV + README and write ARTIFACTS.md in the folder; records the live URL only if --fetch-url answered 2xx')
    p.add_argument('--manifest', default=None, metavar='PATH',
                   help='write a JSON publish packet to PATH (outside the source folder); uploads nothing')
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
        result['fetch'] = {'url': result['url'], 'status': status, 'note': note}
    verify_ok = True
    if a.verify_artifacts:
        v = verify_checklist(a.folder)
        fetch = result.get('fetch')
        v['fetch'] = fetch
        v['publish_status'] = artifacts_publish_status(fetch)
        result['verification'] = v
        result['artifacts'] = str(write_artifacts(a.folder, v, fetch))
        verify_ok = v['ok']
    if a.manifest:
        result['manifest'] = str(write_manifest(a.manifest, result))
        result['manifest_publish_status'] = build_manifest(result)['publish_status']
    sys.stdout.write(json.dumps(result, indent=2) + '\n' if a.json else render(result))
    return 0 if (result['ok'] and verify_ok) else 1


if __name__ == '__main__':
    sys.exit(main())
