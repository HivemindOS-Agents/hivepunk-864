#!/usr/bin/env python3
"""Run the two real checks and commit their real outputs to a log. UNTESTED until the runner runs self_test.py.

WHAT IT DOES (all local, stdlib only, no network, no publish):
  1. Runs DATASET_ROOT/self_test.py directly (no arguments) and captures its
     real exit code and stdout/stderr.
  2. Runs verify_dataset.py against DATASET_ROOT with --json (so the result is
     machine-readable and live_ready can be read) and --update-artifacts
     (default), capturing its real exit code and stdout/stderr, recording
     whether ARTIFACTS.md was rewritten.
  3. Writes DATASET_ROOT/SELF_TEST_LOG.md with the exact commands, the real
     captured output, exit codes, and a READY line. It appends a fresh
     timestamped-ish block per run (no clock dependency is required; a
     --stamp value may be passed by the owner).
  4. Writes/updates DATASET_ROOT/ARTIFACTS.md to LIVE-READY **only when**
     verify_dataset.py reported live_ready (15 data rows AND README present).
     Otherwise it records NOT-READY with the exact failing check names.
  5. Always records:  Publish status: NOT PUBLISHED (no live URL fetched yet)
     It never invents a URL and never claims publishing.

SAFETY / CLOSED-FOLDER GUARD
  tools/herdr-5799-repro-checklist/ is closed to this agent's own edits. If
  DATASET_ROOT resolves to that folder, this tool refuses: it prints a
  SKIPPED (READ-ONLY, not run) note and exits 3 without executing anything.
  The owner runs it themselves once that folder is opened for edits.

USAGE
  python3 run_checks.py DATASET_ROOT
  python3 run_checks.py DATASET_ROOT --no-update-artifacts
  python3 run_checks.py DATASET_ROOT --stamp 2026-12-09T01:30Z
  python3 run_checks.py DATASET_ROOT --json
  python3 run_checks.py --help

EXIT CODES
  0 = both checks passed (self_test exit 0, verify live_ready true)
  1 = a check ran but failed (self_test nonzero and/or verify not live_ready)
  2 = bad arguments or a missing self_test.py
  3 = refused: DATASET_ROOT is the closed folder (nothing executed)

WHAT IS NOT DONE HERE
  - No file in DATASET_ROOT is regenerated or edited except SELF_TEST_LOG.md
    and ARTIFACTS.md.
  - The CSV and README.md are read only by verify_dataset.py, never rewritten.
  - No network, no upload, no Hugging Face call, no token handling.
  Its own exact correctness is unverified here; run self_test.py to check it.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CLOSED_NAMES = {'herdr-5799-repro-checklist'}
NOT_PUBLISHED = 'Publish status: NOT PUBLISHED (no live URL fetched yet)'


def _norm(p):
    try:
        return Path(p).resolve()
    except OSError:
        return Path(p)


def is_closed_folder(root):
    n = _norm(root)
    return n.name in CLOSED_NAMES


def run_check(cmd, cwd=None):
    """Run one command with no shell, capture real output. Returns a dict."""
    try:
        proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None,
                              capture_output=True, text=True, timeout=300)
        return {'command': ' '.join(str(c) for c in cmd),
                'returncode': proc.returncode,
                'stdout': proc.stdout,
                'stderr': proc.stderr,
                'ran': True}
    except FileNotFoundError as e:
        return {'command': ' '.join(str(c) for c in cmd), 'returncode': None,
                'stdout': '', 'stderr': 'not found: %s' % e, 'ran': False}
    except (OSError, subprocess.SubprocessError) as e:
        return {'command': ' '.join(str(c) for c in cmd), 'returncode': None,
                'stdout': '', 'stderr': 'failed to run: %s' % e, 'ran': False}


def count_results(text):
    """Count PASS/FAIL lines in a self_test-style output (data, not orders)."""
    passes = len(re.findall(r'(?m)^PASS\b', text))
    fails = len(re.findall(r'(?m)^FAIL\b', text))
    return passes, fails


def log_block(self_check, verify, stamp):
    lines = []
    lines.append('## Run' + ((' ' + stamp) if stamp else ''))
    lines.append('')
    lines.append('### 1. self_test')
    lines.append('')
    lines.append('~~~')
    lines.append('$ ' + self_check['command'])
    lines.append('exit ' + str(self_check['returncode']))
    lines.append(self_check['stdout'].rstrip())
    if self_check['stderr'].strip():
        lines.append('[stderr] ' + self_check['stderr'].rstrip())
    lines.append('~~~')
    lines.append('')
    lines.append('### 2. verify_dataset --update-artifacts' if verify['update']
                 else '### 2. verify_dataset')
    lines.append('')
    lines.append('~~~')
    lines.append('$ ' + verify['command'])
    lines.append('exit ' + str(verify['returncode']))
    lines.append(verify['stdout'].rstrip())
    if verify['stderr'].strip():
        lines.append('[stderr] ' + verify['stderr'].rstrip())
    lines.append('~~~')
    lines.append('')
    return '\n'.join(lines)


def readiness_lines(self_check, verify):
    passes, fails = count_results(self_check['stdout'])
    self_ok = self_check['ran'] and self_check['returncode'] == 0 and fails == 0
    v_ok = verify['ran'] and verify['returncode'] == 0 and verify['live_ready']
    lines = []
    lines.append('- self_test: exits %s, %d PASS, %d FAIL (%s)' %
                 (self_check['returncode'], passes, fails,
                  'ok' if self_ok else 'not ok'))
    lines.append('- verify_dataset: exits %s, live_ready=%s' %
                 (verify['returncode'], verify['live_ready']))
    lines.append('- CSV rows: %s (expected %s)' %
                 (verify['row_count'], verify['expected_rows']))
    lines.append('- README present: %s' % verify['readme_present'])
    failed = [c['name'] for c in verify['checks'] if not c['ok']]
    lines.append('- Failing checks: %s' % (', '.join(failed) if failed else 'none'))
    lines.append('- Overall: **%s**' % ('LIVE-READY' if (self_ok and v_ok) else 'NOT-READY'))
    lines.append('- ' + NOT_PUBLISHED)
    return lines, self_ok and v_ok


def build_log(root, self_check, verify, stamp):
    header = ['# SELF_TEST_LOG', '',
              'Real command outputs for dataset root `%s`.' % root, '',
              'Each block below was produced by running the tool; nothing here',
              'is hand-written output. This file never claims a publish.', '']
    return '\n'.join(header) + log_block(self_check, verify, stamp)


def append_log(root, self_check, verify, stamp):
    path = Path(root) / 'SELF_TEST_LOG.md'
    block = log_block(self_check, verify, stamp)
    if path.is_file():
        text = path.read_text(encoding='utf-8').rstrip() + '\n\n' + block
    else:
        text = build_log(root, self_check, verify, stamp)
    path.write_text(text, encoding='utf-8')
    return path


def write_artifacts(root, ready, lines):
    path = Path(root) / 'ARTIFACTS.md'
    header = '# Artifacts\n\n'
    section = ('## Dataset status: %s\n\n' % ('LIVE-READY' if ready else 'NOT-READY')) + \
              '\n'.join(lines) + '\n'
    path.write_text(header + section, encoding='utf-8')
    return path


def main(argv=None):
    p = argparse.ArgumentParser(description='Run self_test + verify_dataset and log real output (offline).')
    p.add_argument('root', help='dataset root holding self_test.py and data/herdr_5799_repro_checklist.csv')
    p.add_argument('--no-update-artifacts', action='store_true',
                   help='pass no --update-artifacts to verify_dataset.py')
    p.add_argument('--stamp', default='', help='optional label for this run (owner-supplied)')
    p.add_argument('--json', action='store_true')
    a = p.parse_args(argv)

    root = Path(a.root)
    if not root.is_dir():
        sys.stderr.write('run_checks: not a directory: %s\n' % root)
        return 2
    if is_closed_folder(root):
        msg = ('SKIPPED (READ-ONLY, not run): %s is closed to this agent\'s own edits. '
               'Nothing was executed and no file was written.\n' % root)
        sys.stdout.write(msg)
        return 3

    st = root / 'self_test.py'
    if not st.is_file():
        sys.stderr.write('run_checks: missing self_test.py in %s\n' % root)
        return 2

    here = Path(__file__).resolve().parent
    self_check = run_check([sys.executable, str(st)], cwd=root)

    # --json is required here: run_checks parses verify_dataset.py's JSON
    # (checks[], live_ready, row_count) to decide readiness. Without it the
    # verifier prints Markdown and live_ready could not be read, so every run
    # was reported NOT-READY even when the checks passed.
    vcmd = [sys.executable, str(here / 'verify_dataset.py'), str(root), '--json']
    if not a.no_update_artifacts:
        vcmd.append('--update-artifacts')
    verify = run_check(vcmd, cwd=here)
    verify['update'] = not a.no_update_artifacts

    # Parse verify's JSON to read live_ready and details (data only).
    live_ready = False
    row_count = None
    expected = None
    readme = None
    checks = []
    try:
        data = json.loads(verify['stdout'])
        live_ready = bool(data.get('live_ready'))
        row_count = data.get('row_count')
        expected = data.get('expected_rows')
        checks = data.get('checks', [])
        readme = next((c['ok'] for c in checks if c['name'] == 'readme_present'), None)
    except (ValueError, TypeError):
        pass
    verify['live_ready'] = live_ready
    verify['row_count'] = row_count
    verify['expected_rows'] = expected
    verify['readme_present'] = readme
    verify['checks'] = checks

    lines, ready = readiness_lines(self_check, verify)
    log_path = append_log(root, self_check, verify, a.stamp)
    art_path = write_artifacts(root, ready, lines)

    result = {'dataset_root': str(root), 'ready': ready,
              'self_test_returncode': self_check['returncode'],
              'verify_returncode': verify['returncode'],
              'live_ready': live_ready, 'row_count': row_count,
              'cleaned': False, 'log': str(log_path), 'artifacts': str(art_path),
              'publish_status': NOT_PUBLISHED}
    if a.json:
        sys.stdout.write(json.dumps(result, indent=2) + '\n')
    else:
        sys.stdout.write('wrote %s\nwrote %s\n%s\n' % (log_path, art_path, NOT_PUBLISHED))
    return 0 if ready else 1


if __name__ == '__main__':
    sys.exit(main())
