#!/usr/bin/env python3
"""Read-only real-folder check for herdr-5799-repro-checklist. Stdlib only.

Runs build_packet verification against the sibling source folder without
modifying/regenerating it, writes the packet OUTSIDE that source folder
(default: this tool's folder/real_run_packet.json), records as-is
sha256/bytes, and snapshots source hashes before/after to prove unchanged.
Packet always says NOT PUBLISHED with fetched_live_url=null: no network,
no upload, no live URL claimed.

Usage:
  python3 real_run.py [--source ../herdr-5799-repro-checklist] [--out real_run_packet.json]
Exit: 0=verified+packet, 1=verification/source-changed failure, 2=bad args/missing source/out inside source.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_packet as bp  # noqa: E402


def sha256_of(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def snapshot(root):
    root = Path(root)
    out = {}
    for rel in ['README.md']:
        p = root / rel
        if p.is_file():
            out[rel] = {'bytes': p.stat().st_size, 'sha256': sha256_of(p)}
    data = root / 'data'
    if data.is_dir():
        for p in sorted(x for x in data.rglob('*') if x.is_file()):
            out[p.relative_to(root).as_posix()] = {'bytes': p.stat().st_size, 'sha256': sha256_of(p)}
    return out


def run_real_check(source, out_path):
    source = Path(source)
    out_path = Path(out_path)
    if not source.is_dir():
        return 2, None, ['source missing: %s' % source]
    try:
        out_resolved = out_path.resolve()
        src_resolved = source.resolve()
    except OSError as e:
        return 2, None, ['path error: %s' % e]
    if out_resolved == src_resolved or src_resolved in out_resolved.parents:
        return 2, None, ['--out must be outside source folder']
    before = snapshot(source)
    packet = bp.build_packet(source)
    # Attach snapshot proof and explicit expectations for the record.
    packet['real_run_source'] = str(source)
    packet['snapshot_before'] = before
    packet['required_readme'] = 'README.md non-empty'
    packet['required_csv_columns'] = bp.COLUMNS
    packet['expected_csv_data_rows'] = bp.EXPECTED_ROWS
    after = snapshot(source)
    packet['snapshot_after'] = after
    packet['source_unchanged'] = (before == after)
    failures = list(packet.get('verification_failures') or [])
    if not packet['source_unchanged']:
        failures.append('source changed during read-only run')
    if packet.get('fetched_live_url') is not None or packet.get('url_status') is not None:
        failures.append('packet must not claim a fetched live URL')
    if not str(packet.get('publish_status', '')).startswith('NOT PUBLISHED'):
        failures.append('packet publish_status must start NOT PUBLISHED')
    packet['verification_failures'] = failures
    packet['verification_ok'] = not failures
    if failures:
        return 1, packet, failures
    out_resolved.parent.mkdir(parents=True, exist_ok=True)
    out_resolved.write_text(json.dumps(packet, indent=2) + '\n', encoding='utf-8')
    return 0, packet, []


def main(argv=None):
    p = argparse.ArgumentParser(description='Read-only real-folder packet check (NOT PUBLISHED).')
    p.add_argument('--source', default=str(HERE.parent / 'herdr-5799-repro-checklist'))
    p.add_argument('--out', default=str(HERE / 'real_run_packet.json'))
    a = p.parse_args(argv)
    code, packet, failures = run_real_check(a.source, a.out)
    if code == 2:
        for f in failures:
            print('FAIL ' + f)
        return 2
    if failures:
        for f in failures:
            print('FAIL ' + f)
        return 1
    print('PASS README.md non-empty')
    print('PASS CSV columns %s' % ','.join(bp.COLUMNS))
    print('PASS CSV data rows %d' % bp.EXPECTED_ROWS)
    for entry in packet['files']:
        print('PASS as-is %s bytes=%d sha256=%s' % (entry['path'], entry['bytes'], entry['sha256']))
    print('PASS source unchanged read-only')
    print('PASS packet written: %s' % Path(a.out).resolve())
    print('repo_id=%s publish_status=%s fetched_live_url=null' % (packet['repo_id'], packet['publish_status']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
