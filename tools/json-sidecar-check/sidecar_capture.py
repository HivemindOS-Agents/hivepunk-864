#!/usr/bin/env python3
"""Run a folder's self_test.py alone and write txt + JSON sidecar. Stdlib only.

Usage:
  python3 sidecar_capture.py --folder DIR --out OUT.txt [--json-out PATH|none]
  python3 sidecar_capture.py --folder DIR --verify-record OUT.txt
  python3 sidecar_capture.py --validate-record OUT.txt
  python3 sidecar_capture.py --compare-record A.txt B.txt
Default JSON sidecar: OUT + '.json'.
Exit: 0 PASSED (capture) / VERIFIED, VALID or MATCH (verify/validate/compare),
1 other verdict, mismatch, invalid record or differing records, 2 refusal.
Refusals: --out/JSON inside/equal to folder, folder has no self_test.py,
--verify-record/--validate-record/--compare-record combined with --out/etc.
Never edits the tested folder; never fetches or publishes.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def _inside(path, folder):
    p = Path(path).resolve()
    r = Path(folder).resolve()
    return p == r or r in p.parents


def fingerprint(folder):
    out = {}
    folder = Path(folder)
    for p in sorted(folder.rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            try:
                st = p.stat()
                stamp = '%s:%s:%s' % (st.st_size, st.st_mtime_ns, st.st_ctime_ns)
            except OSError:
                stamp = 'stat-failed'
            out[p.relative_to(folder).as_posix()] = '%s:%s' % (hashlib.sha256(p.read_bytes()).hexdigest(), stamp)
    return out


def _decode(b):
    if b is None:
        return '', False
    if isinstance(b, str):
        return b, False
    try:
        return b.decode('utf-8'), False
    except UnicodeDecodeError:
        return b.decode('utf-8', errors='replace'), True


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')


def fence(text):
    runs = re.findall('~+', text)
    n = max([len(m) for m in runs] + [2]) + 1
    return '~' * n


def capture(folder, timeout=300):
    folder = Path(folder)
    if not (folder / 'self_test.py').is_file():
        raise ValueError('no self_test.py in %s' % folder)
    before = fingerprint(folder)
    started = _now()
    env = dict(os.environ)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    timed_out = False
    try:
        r = subprocess.run([sys.executable, 'self_test.py'], cwd=str(folder), capture_output=True, timeout=timeout, env=env)
        out_b, err_b, code = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        out_b, err_b, code = exc.stdout, exc.stderr, None
    finished = _now()
    after = fingerprint(folder)
    stdout, lossy_o = _decode(out_b)
    stderr, lossy_e = _decode(err_b)
    changed = before != after
    if timed_out:
        verdict = 'TIMED OUT'
    elif changed:
        verdict = 'NOT CLEAN'
    elif code == 0:
        verdict = 'PASSED'
    else:
        verdict = 'FAILED'
    return {
        'folder': str(folder),
        'command': 'cd %s && python3 self_test.py' % folder,
        'started': started, 'finished': finished,
        'python': sys.version.split()[0],
        'exit_code': code, 'timed_out': timed_out,
        'folder_changed': changed,
        'changed_files': sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k)),
        'stdout': stdout, 'stderr': stderr,
        'stdout_sha256': hashlib.sha256(stdout.encode('utf-8')).hexdigest(),
        'lossy_decode': lossy_o or lossy_e,
        'verdict': verdict,
    }


def summary_obj(rec):
    return {
        'verdict': rec['verdict'],
        'exit_code': rec['exit_code'],
        'folder_changed_by_run': rec['folder_changed'],
        'stdout_sha256': rec['stdout_sha256'],
    }


def render_txt(rec):
    f = fence(rec['stdout'] + rec['stderr'])
    lines = ['# Self-test record', '',
             'verdict: %s' % rec['verdict'],
             'command: %s' % rec['command'],
             'exit_code: %s' % rec['exit_code'],
             'started: %s' % rec['started'],
             'finished: %s' % rec['finished'],
             'python: %s' % rec['python'],
             'folder_changed_by_run: %s' % rec['folder_changed'],
             'stdout_sha256: %s' % rec['stdout_sha256']]
    if rec['changed_files']:
        lines.append('changed_files: %s' % ', '.join(rec['changed_files']))
    if rec['lossy_decode']:
        lines.append('note: output was not valid UTF-8; some bytes shown as replacement characters')
    lines += ['', '## stdout (verbatim)', '', f, rec['stdout'].rstrip('\n'), f, '',
              '## stderr (verbatim)', '', f, rec['stderr'].rstrip('\n'), f, '']
    return '\n'.join(lines)


def default_json_path(out):
    return str(out) + '.json'


def parse_record(text):
    '''Extract verdict/exit_code/stdout_sha256 lines written by render_txt.'''
    out = {}
    for line in text.splitlines():
        for key in ('verdict', 'exit_code', 'stdout_sha256', 'folder_changed_by_run'):
            prefix = key + ': '
            if line.startswith(prefix):
                out[key] = line[len(prefix):].strip()
    return out


def extract_block(text, header):
    '''Return content lines of the fenced block after header, or None.'''
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == header:
            j = i + 1
            while j < len(lines) and lines[j].strip() == '':
                j += 1
            if j >= len(lines) or not re.fullmatch('~{3,}', lines[j].strip()):
                return None
            f = lines[j].strip()
            body = []
            for k in range(j + 1, len(lines)):
                if lines[k].strip() == f:
                    return body
                body.append(lines[k])
            return None
    return None


def validate_record(record_path):
    '''Check a recorded txt (+ JSON sidecar if present) without re-running.
    Returns (exit_code, lines): 0 valid, 1 invalid/tampered, 2 unusable.'''
    rec_path = Path(record_path)
    if not rec_path.is_file():
        return 2, ['REFUSED: no such record: %s' % rec_path]
    text = rec_path.read_text(encoding='utf-8', errors='replace')
    recorded = parse_record(text)
    missing = [k for k in ('verdict', 'exit_code', 'stdout_sha256') if k not in recorded]
    if missing:
        return 2, ['USAGE: record %s missing field(s): %s' % (rec_path, ', '.join(missing))]
    sidecar = Path(default_json_path(str(rec_path)))
    sidecar_obj = None
    if sidecar.is_file():
        try:
            sidecar_obj = json.loads(sidecar.read_text(encoding='utf-8'))
        except ValueError as exc:
            return 2, ['USAGE: unparseable JSON sidecar %s: %s' % (sidecar, exc)]
    lines = ['record=%s' % rec_path.resolve()]
    problems = []
    body = extract_block(text, '## stdout (verbatim)')
    if body is None:
        lines.append('stdout_block MISSING')
        problems.append('stdout_block')
    else:
        block = '\n'.join(body)
        candidates = [block, block + '\n'] if block else ['']
        hashes = [hashlib.sha256(c.encode('utf-8')).hexdigest() for c in candidates]
        hit = recorded['stdout_sha256'] in hashes
        variant = 'as-is' if hashes[0] == recorded['stdout_sha256'] else 'plus-trailing-newline'
        lines.append('stdout_sha256 recorded=%s recomputed=%s %s (%s)' % (recorded['stdout_sha256'], hashes[0], 'MATCH' if hit else 'MISMATCH', variant if hit else 'neither variant'))
        if not hit:
            problems.append('stdout_sha256')
    if extract_block(text, '## stderr (verbatim)') is None:
        lines.append('stderr_block MISSING')
        problems.append('stderr_block')
    else:
        lines.append('stderr_block present')
    if recorded['verdict'] not in ('PASSED', 'FAILED', 'NOT CLEAN', 'TIMED OUT'):
        lines.append('verdict recorded=%s UNKNOWN' % recorded['verdict'])
        problems.append('verdict')
    try:
        int(recorded['exit_code'])
    except ValueError:
        lines.append('exit_code recorded=%s NOT-AN-INT' % recorded['exit_code'])
        problems.append('exit_code')
    if sidecar_obj is not None:
        for k in ('verdict', 'exit_code', 'stdout_sha256'):
            got = sidecar_obj.get(k)
            match = str(got) == recorded[k]
            lines.append('json.%s recorded=%r txt=%s %s' % (k, got, recorded[k], 'MATCH' if match else 'MISMATCH'))
            if not match:
                problems.append('json.' + k)
    lines.append('VERDICT: %s' % ('INVALID ' + ','.join(problems) if problems else 'VALID'))
    return (1 if problems else 0), lines


def _load_record(path):
    '''Return (fields dict, sidecar obj or None, error line or None).'''
    p = Path(path)
    if not p.is_file():
        return None, None, 'REFUSED: no such record: %s' % p
    fields = parse_record(p.read_text(encoding='utf-8', errors='replace'))
    missing = [k for k in ('verdict', 'exit_code', 'stdout_sha256') if k not in fields]
    if missing:
        return None, None, 'USAGE: record %s missing field(s): %s' % (p, ', '.join(missing))
    sidecar = Path(default_json_path(str(p)))
    sobj = None
    if sidecar.is_file():
        try:
            sobj = json.loads(sidecar.read_text(encoding='utf-8'))
        except ValueError as exc:
            return None, None, 'USAGE: unparseable JSON sidecar %s: %s' % (sidecar, exc)
    return fields, sobj, None


def compare_records(path_a, path_b):
    '''Compare two records (+ sidecars if present) without re-running.
    Returns (exit_code, lines): 0 identical, 1 differ, 2 unusable.'''
    fa, sa, err = _load_record(path_a)
    if err:
        return 2, [err]
    fb, sb, err = _load_record(path_b)
    if err:
        return 2, [err]
    lines = ['record_a=%s' % Path(path_a).resolve(), 'record_b=%s' % Path(path_b).resolve()]
    problems = []
    for k in ('verdict', 'exit_code', 'stdout_sha256', 'folder_changed_by_run'):
        va, vb = fa.get(k), fb.get(k)
        if va is None and vb is None:
            continue
        match = va == vb
        lines.append('%s a=%s b=%s %s' % (k, va, vb, 'MATCH' if match else 'MISMATCH'))
        if not match:
            problems.append(k)
    for label, obj in (('a', sa), ('b', sb)):
        if obj is not None:
            for k in ('verdict', 'exit_code', 'folder_changed_by_run', 'stdout_sha256'):
                lines.append('json_%s.%s=%r' % (label, k, obj.get(k)))
    if (sa is None) != (sb is None):
        lines.append('json_sidecar presence a=%s b=%s MISMATCH' % (sa is not None, sb is not None))
        problems.append('json_sidecar_presence')
    elif sa is not None and sb is not None:
        for k in ('verdict', 'exit_code', 'folder_changed_by_run', 'stdout_sha256'):
            match = sa.get(k) == sb.get(k)
            lines.append('json.%s a=%r b=%r %s' % (k, sa.get(k), sb.get(k), 'MATCH' if match else 'MISMATCH'))
            if not match:
                problems.append('json.' + k)
    lines.append('VERDICT: %s' % ('DIFFER ' + ','.join(problems) if problems else 'MATCH'))
    return (1 if problems else 0), lines


def verify_record(folder, record_path, timeout=300):
    '''Re-run capture and compare with a recorded txt (+json sidecar if present).
    Returns (exit_code, lines): 0 verified, 1 mismatch, 2 unusable record.'''
    rec_path = Path(record_path)
    if not rec_path.is_file():
        return 2, ['REFUSED: no such record: %s' % rec_path]
    recorded = parse_record(rec_path.read_text(encoding='utf-8', errors='replace'))
    missing = [k for k in ('verdict', 'exit_code', 'stdout_sha256') if k not in recorded]
    if missing:
        return 2, ['USAGE: record %s missing field(s): %s' % (rec_path, ', '.join(missing))]
    sidecar = Path(default_json_path(str(rec_path)))
    sidecar_obj = None
    if sidecar.is_file():
        try:
            sidecar_obj = json.loads(sidecar.read_text(encoding='utf-8'))
        except ValueError as exc:
            return 2, ['USAGE: unparseable JSON sidecar %s: %s' % (sidecar, exc)]
    if not (Path(folder) / 'self_test.py').is_file():
        return 2, ['REFUSED: %s has no self_test.py' % folder]
    rec = capture(folder, timeout)
    fresh = {'verdict': rec['verdict'], 'exit_code': str(rec['exit_code']),
             'stdout_sha256': rec['stdout_sha256']}
    lines = ['record=%s' % rec_path.resolve(), 'folder=%s' % folder]
    problems = []
    for k in ('verdict', 'exit_code', 'stdout_sha256'):
        match = recorded.get(k) == fresh[k]
        lines.append('%s recorded=%s fresh=%s %s' % (k, recorded.get(k), fresh[k], 'MATCH' if match else 'MISMATCH'))
        if not match:
            problems.append(k)
    if sidecar_obj is not None:
        for k in ('verdict', 'exit_code', 'folder_changed_by_run', 'stdout_sha256'):
            want = summary_obj(rec)[k]
            got = sidecar_obj.get(k)
            match = got == want
            lines.append('json.%s recorded=%r fresh=%r %s' % (k, got, want, 'MATCH' if match else 'MISMATCH'))
            if not match:
                problems.append('json.' + k)
    if rec['folder_changed']:
        lines.append('note: this verification run changed the tested folder')
    lines.append('VERDICT: %s' % ('MISMATCH ' + ','.join(problems) if problems else 'VERIFIED'))
    return (1 if problems else 0), lines


def write_text(path, text):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


def run(folder, out, json_out=None, timeout=300):
    folder = Path(folder)
    if not out:
        print('REFUSED: --out is required unless --verify-record, --validate-record or --compare-record is given')
        return 2
    if _inside(out, folder):
        print('REFUSED: --out must be outside the tested folder: %s' % out)
        return 2
    write_json = json_out != 'none'
    json_path = None
    if write_json:
        json_path = json_out if json_out else default_json_path(out)
        if _inside(json_path, folder):
            print('REFUSED: JSON sidecar must be outside the tested folder: %s' % json_path)
            return 2
    if not (folder / 'self_test.py').is_file():
        print('REFUSED: %s has no self_test.py' % folder)
        return 2
    rec = capture(folder, timeout)
    write_text(out, render_txt(rec))
    print('verdict=%s exit_code=%s record=%s' % (rec['verdict'], rec['exit_code'], Path(out).resolve()))
    if write_json:
        write_text(json_path, json.dumps(summary_obj(rec), indent=2, sort_keys=True) + '\n')
        print('json_sidecar=%s' % Path(json_path).resolve())
    print('JSON_SUMMARY ' + json.dumps(summary_obj(rec), sort_keys=True))
    return 0 if rec['verdict'] == 'PASSED' and rec['exit_code'] == 0 and not rec['folder_changed'] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description='Run self_test.py alone; write verbatim txt and JSON sidecar outside the folder, verify an existing record by re-running, validate one without re-running, or compare two records.')
    ap.add_argument('--folder', default=None)
    ap.add_argument('--out', default=None, help='txt record path, outside --folder (required unless --verify-record/--validate-record/--compare-record)')
    ap.add_argument('--verify-record', default=None, help='existing txt record to verify by re-running; writes nothing')
    ap.add_argument('--validate-record', default=None, help='existing txt record to validate internally without re-running; writes nothing')
    ap.add_argument('--compare-record', nargs=2, default=None, metavar=('A', 'B'), help='two txt records (each with optional .json sidecar) to compare without re-running; writes nothing')
    ap.add_argument('--json-out', default=None, help="JSON sidecar path (default: --out + .json); 'none' writes no file")
    ap.add_argument('--timeout', type=float, default=300)
    a = ap.parse_args(argv)
    if a.compare_record:
        if a.verify_record or a.validate_record or a.out or a.json_out or a.folder:
            print('REFUSED: --compare-record cannot be combined with --verify-record/--validate-record/--out/--json-out/--folder')
            return 2
        code, lines = compare_records(a.compare_record[0], a.compare_record[1])
        for line in lines:
            print(line)
        return code
    if a.validate_record:
        if a.verify_record or a.out or a.json_out or a.folder:
            print('REFUSED: --validate-record cannot be combined with --verify-record/--out/--json-out/--folder')
            return 2
        code, lines = validate_record(a.validate_record)
        for line in lines:
            print(line)
        return code
    if a.verify_record:
        if a.out or a.json_out:
            print('REFUSED: --verify-record cannot be combined with --out/--json-out')
            return 2
        if not a.folder:
            print('USAGE: --folder is required with --verify-record')
            return 2
        code, lines = verify_record(a.folder, a.verify_record, timeout=a.timeout)
        for line in lines:
            print(line)
        return code
    if not a.folder:
        print('USAGE: --folder is required with --out (or use --validate-record/--compare-record)')
        return 2
    return run(a.folder, a.out, json_out=a.json_out, timeout=a.timeout)


if __name__ == '__main__':
    sys.exit(main())
