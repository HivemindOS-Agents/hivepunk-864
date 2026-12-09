#!/usr/bin/env python3
"""Offline self-test: runs check_usage on USAGE.md and on synthetic bad/good copies."""
import io
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_usage as cu  # noqa: E402

FAIL = []


def check(name, cond):
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond:
        FAIL.append(name)


def run_main(args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = cu.main(args)
    return code, buf.getvalue()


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
    code, out = run_main([str(usage)])
    check('cli on USAGE.md exit0', code == 0 and 'PASS' in out)
    code, out = run_main([])
    check('cli default path exit0', code == 0)
    code, out = run_main(['a', 'b'])
    check('cli bad args exit2', code == 2)
    with tempfile.TemporaryDirectory() as t:
        bad = Path(t) / 'USAGE.md'
        bad.write_text('# nothing here\n', encoding='utf-8')
        failures = cu.check_usage(bad)
        check('synthetic bad file fails', len(failures) >= 3)
        check('bad file names missing flags', any('--fetch-url' in f for f in failures))
        code, out = run_main([str(bad)])
        check('cli bad file exit1', code == 1 and 'FAIL' in out)
        good = Path(t) / 'good' / 'USAGE.md'
        good.parent.mkdir()
        good.write_text(text, encoding='utf-8')
        check('copy of USAGE passes', cu.check_usage(good) == [])
        missing = Path(t) / 'nope' / 'USAGE.md'
        check('missing file reported', cu.check_usage(missing) != [])
    print('NOTE synthetic copies only; no network; no upload; no publish or live URL claimed')
    print('--- %d failure(s) ---' % len(FAIL))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
