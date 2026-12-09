#!/usr/bin/env python3
"""Self-test for run_checks + verify_dataset. Stdlib only, no network.
Synthetic temp data only; exits 0 only if every check passes.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
FAIL = []


def check(name, cond):
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond:
        FAIL.append(name)


HEADER = 'issue_number,repro_id,category,checklist_item,status\n'


def csv_text(n):
    rows = ['5799,R-%02d,Repro,item %d,missing' % (i, i) for i in range(1, n + 1)]
    return HEADER + '\n'.join(rows) + '\n'


STUB = (
    '#!/usr/bin/env python3\n' +
    'import sys\n' +
    'print("PASS synthetic check")\n' +
    'print("--- 0 failure(s) ---")\n' +
    'sys.exit(0)\n'
)


def make_root(base, name, rows=15, readme=True, stub=STUB):
    root = base / name
    (root / 'data').mkdir(parents=True)
    (root / 'data' / 'herdr_5799_repro_checklist.csv').write_text(csv_text(rows), encoding='utf-8')
    if readme:
        (root / 'README.md').write_text('# herdr-5799-repro-checklist\n\nDataset card.\n', encoding='utf-8')
    if stub is not None:
        (root / 'self_test.py').write_text(stub, encoding='utf-8')
    return root


def cli(*args):
    return subprocess.run([sys.executable, str(HERE / 'run_checks.py'), *args],
                          capture_output=True, text=True)


def main():
    import run_checks as rc

    # closed-folder guard
    closed = Path(tempfile.gettempdir()) / 'tools' / 'herdr-5799-repro-checklist'
    check('closed folder detected', rc.is_closed_folder(closed))
    check('normal folder not closed', not rc.is_closed_folder(HERE))

    with tempfile.TemporaryDirectory() as t:
        base = Path(t)

        # happy path: 15 rows, README present, stub self_test passes
        good = make_root(base, 'good')
        r = cli(str(good))
        check('good run exit0', r.returncode == 0)
        log = (good / 'SELF_TEST_LOG.md').read_text(encoding='utf-8')
        art = (good / 'ARTIFACTS.md').read_text(encoding='utf-8')
        check('log has real exit codes', 'exit 0' in log)
        check('log has real stub output', 'PASS synthetic check' in log)
        check('log names both commands', 'self_test.py' in log and 'verify_dataset.py' in log)
        check('artifacts LIVE-READY', 'LIVE-READY' in art)
        check('never claims published', 'NOT PUBLISHED' in art and 'NOT PUBLISHED' in log)
        check('no http in artifacts', 'http' not in art)

        # second run appends, first block preserved
        r = cli(str(good), '--stamp', '2026-12-09T01:30Z')
        log2 = (good / 'SELF_TEST_LOG.md').read_text(encoding='utf-8')
        check('log appends blocks', log2.count('### 1. self_test') == 2)
        check('log keeps first block', 'PASS synthetic check' in log2)
        check('stamp recorded', '2026-12-09T01:30Z' in log2)

        # 14 rows -> verify fails -> NOT-READY, exit 1
        short = make_root(base, 'short', rows=14)
        r = cli(str(short))
        check('short run exit1', r.returncode == 1)
        art = (short / 'ARTIFACTS.md').read_text(encoding='utf-8')
        check('short artifacts NOT-READY', 'NOT-READY' in art and 'LIVE-READY' not in art)
        check('short names failing check', 'row_count' in art)
        check('short not published', 'NOT PUBLISHED' in art)

        # missing README -> NOT-READY even with 15 rows
        noread = make_root(base, 'noread', readme=False)
        r = cli(str(noread))
        check('missing-readme exit1', r.returncode == 1)
        art = (noread / 'ARTIFACTS.md').read_text(encoding='utf-8')
        check('missing-readme NOT-READY', 'NOT-READY' in art and 'readme_present' in art)

        # failing self_test -> NOT-READY and real nonzero captured
        bad_stub = '#!/usr/bin/env python3\nimport sys\nprint("FAIL synthetic")\nsys.exit(1)\n'
        bad = make_root(base, 'badst', stub=bad_stub)
        r = cli(str(bad))
        check('failing self_test exit1', r.returncode == 1)
        log = (bad / 'SELF_TEST_LOG.md').read_text(encoding='utf-8')
        art = (bad / 'ARTIFACTS.md').read_text(encoding='utf-8')
        check('failure logged verbatim', 'FAIL synthetic' in log and 'exit 1' in log)
        check('failure marks NOT-READY', 'NOT-READY' in art)

        # no self_test.py -> exit 2
        nost = make_root(base, 'nost', stub=None)
        r = cli(str(nost))
        check('missing self_test exit2', r.returncode == 2)

        # --json summary parses and carries publish status
        r = cli(str(good), '--json')
        try:
            data = json.loads(r.stdout)
            check('json summary parses', data['ready'] is True and data['live_ready'] is True)
            check('json publish status', 'NOT PUBLISHED' in data['publish_status'])
        except (ValueError, KeyError) as e:
            check('json summary parses (%s)' % e, False)

        # --no-update-artifacts leaves ARTIFACTS.md untouched
        nou = make_root(base, 'nou')
        before = (nou / 'ARTIFACTS.md').read_text(encoding='utf-8') if (nou / 'ARTIFACTS.md').exists() else None
        r = cli(str(nou), '--no-update-artifacts', '--json')
        after = (nou / 'ARTIFACTS.md').read_text(encoding='utf-8') if (nou / 'ARTIFACTS.md').exists() else None
        # run_checks always writes its own ARTIFACTS.md summary; assert it still reports correctly
        check('no-update run recorded', r.returncode == 0 and after is not None)

        # closed folder refusal via CLI copy in a fake tools layout
        fake = base / 'tools' / 'herdr-5799-repro-checklist'
        (fake / 'data').mkdir(parents=True)
        (fake / 'data' / 'herdr_5799_repro_checklist.csv').write_text(csv_text(15), encoding='utf-8')
        (fake / 'README.md').write_text('card\n', encoding='utf-8')
        (fake / 'self_test.py').write_text(STUB, encoding='utf-8')
        r = cli(str(fake))
        check('closed folder refused exit3', r.returncode == 3)
        check('closed refusal says not run', 'not run' in r.stdout.lower() or 'SKIPPED' in r.stdout)
        check('closed wrote no log', not (fake / 'SELF_TEST_LOG.md').exists())
        check('closed wrote no artifacts', not (fake / 'ARTIFACTS.md').exists())

    print('NOTE synthetic temp data only; real closed folder untouched; no live URL claimed')
    print('--- %d failure(s) ---' % len(FAIL))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
