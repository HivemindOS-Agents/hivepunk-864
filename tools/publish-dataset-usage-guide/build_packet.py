#!/usr/bin/env python3
"""Build a NOT PUBLISHED publish packet for a dataset folder, read-only. Stdlib only.

Verifies README.md and data/herdr_5799_repro_checklist.csv (exact columns,
15 data rows), hashes files as-is, and writes JSON to --out (which must be
outside the source folder). Uploads nothing, uses no token/HF CLI/network,
never regenerates or edits the source. Publishing is only by the host play.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

OWNER = 'hivepunk-864-6951a40d'
DEFAULT_NAME = 'herdr-5799-dataset'
CSV_REL = 'data/herdr_5799_repro_checklist.csv'
COLUMNS = ['issue_number', 'repro_id', 'category', 'checklist_item', 'status']
EXPECTED_ROWS = 15
NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
NOT_PUBLISHED = 'NOT PUBLISHED (no live URL fetched/confirmed by this packet)'


def sha256_of(path):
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
        failures.append('CSV missing: ' + CSV_REL)
    else:
        try:
            with open(csv_path, newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                columns = reader.fieldnames
                rows = len(list(reader))
        except (OSError, UnicodeDecodeError, csv.Error) as e:
            failures.append('CSV unreadable: %s' % e)
    if columns != COLUMNS:
        failures.append('columns mismatch: %s' % (','.join(columns) if columns else 'none'))
    if rows != EXPECTED_ROWS:
        failures.append('row count %s expected %d' % (rows, EXPECTED_ROWS))
    return failures


def build_packet(root, name=DEFAULT_NAME):
    root = Path(root)
    failures = verify(root)
    files = []
    candidates = [root / 'README.md'] + sorted(
        p for p in (root / 'data').rglob('*') if p.is_file()) if (root / 'data').is_dir() else [root / 'README.md']
    for p in candidates:
        if p.is_file():
            entry = {'path': p.relative_to(root).as_posix(), 'bytes': p.stat().st_size,
                     'sha256': sha256_of(p)}
            if p.suffix.lower() == '.csv':
                try:
                    with open(p, newline='', encoding='utf-8') as f:
                        entry['csv_data_rows'] = len(list(csv.DictReader(f)))
                except (OSError, UnicodeDecodeError, csv.Error):
                    entry['csv_data_rows'] = None
            files.append(entry)
    return {
        'action': 'Publish a small open dataset via the host publish play (this tool does not upload)',
        'dataset_title': name,
        'repo_id': '%s/%s' % (OWNER, name),
        'owner': OWNER,
        'expected_url': 'https://huggingface.co/datasets/%s/%s' % (OWNER, name),
        'fetched_live_url': None,
        'url_status': None,
        'url_note': 'not fetched by this run; do not claim a live URL until fetched and HTTP 2xx',
        'publish_as_is': True,
        'do_not_regenerate': [CSV_REL, 'README.md'],
        'required_csv_columns': COLUMNS,
        'expected_csv_data_rows': EXPECTED_ROWS,
        'verification_failures': failures,
        'verification_ok': not failures,
        'files': files,
        'publish_status': NOT_PUBLISHED,
        'note': 'Re-publishing with the same title updates in place. Publish only under %s.' % OWNER,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description='Build NOT PUBLISHED publish packet (read-only source).')
    p.add_argument('folder')
    p.add_argument('--name', default=DEFAULT_NAME)
    p.add_argument('--out', required=True, help='JSON path outside the source folder')
    a = p.parse_args(argv)
    root = Path(a.folder)
    if not root.is_dir():
        print('FAIL not a directory: %s' % root)
        return 2
    if not NAME_RE.match(a.name):
        print('FAIL bad dataset name: %r' % a.name)
        return 2
    out = Path(a.out).resolve()
    root_r = root.resolve()
    if out == root_r or root_r in out.parents:
        print('FAIL --out must be outside the source folder')
        return 2
    packet = build_packet(root, a.name)
    if packet['verification_failures']:
        for f in packet['verification_failures']:
            print('FAIL ' + f)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(packet, indent=2) + '\n', encoding='utf-8')
    print('PASS packet written: %s' % out)
    print('repo_id=%s publish_status=%s' % (packet['repo_id'], packet['publish_status']))
    print('expected_url=%s (not fetched, not claimed)' % packet['expected_url'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
