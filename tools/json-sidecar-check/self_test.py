#!/usr/bin/env python3
"""Fixture-only offline self-test for sidecar_capture.py. No network."""
import hashlib
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sidecar_capture as sc  # noqa: E402

FAIL = []


def check(name, cond):
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond:
        FAIL.append(name)


def make(root, name, body):
    d = Path(root) / name
    d.mkdir()
    (d / 'self_test.py').write_text(body)
    (d / 'data.txt').write_text('a,b\n1,2\n')
    return d


def quiet(fn, argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = fn(argv)
    return code, buf.getvalue()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        good_out = 'PASS a\nPASS b\n--- 0 failure(s) ---\n'
        good = make(root, 'good', "print(%r, end='')\n" % good_out)
        before = sc.fingerprint(good)
        out = root / 'records' / 'herdr5799-selftest-sidecar.txt'
        code, text = quiet(sc.main, ['--folder', str(good), '--out', str(out)])
        txt = out.read_text(encoding='utf-8') if out.is_file() else ''
        sidecar = Path(str(out) + '.json')
        obj = json.loads(sidecar.read_text(encoding='utf-8')) if sidecar.is_file() else {}
        h = hashlib.sha256(good_out.encode()).hexdigest()
        check('pass exit0 verbatim txt', code == 0 and good_out.rstrip('\n') in txt and 'verdict: PASSED' in txt and 'exit_code: 0' in txt)
        check('json sidecar default path+fields', obj == {'verdict': 'PASSED', 'exit_code': 0, 'folder_changed_by_run': False, 'stdout_sha256': h})
        check('json summary line matches sidecar', ('JSON_SUMMARY ' + json.dumps(obj, sort_keys=True)) in text)
        check('folder unchanged no pycache', sc.fingerprint(good) == before and not (good / '__pycache__').exists())
        bad = make(root, 'bad', "import sys\nprint('FAIL x')\nsys.stderr.write('boom\\n')\nsys.exit(3)\n")
        out2 = root / 'bad.txt'
        code, text = quiet(sc.main, ['--folder', str(bad), '--out', str(out2)])
        obj2 = json.loads(Path(str(out2) + '.json').read_text(encoding='utf-8'))
        check('fail exit1 sidecar FAILED', code == 1 and obj2['verdict'] == 'FAILED' and obj2['exit_code'] == 3 and 'boom' in out2.read_text(encoding='utf-8'))
        mut = make(root, 'mut', "open('marker.txt','w').write('x')\nprint('PASS')\n")
        out3 = root / 'mut.txt'
        code, _ = quiet(sc.main, ['--folder', str(mut), '--out', str(out3)])
        obj3 = json.loads(Path(str(out3) + '.json').read_text(encoding='utf-8'))
        check('mutating NOT CLEAN sidecar', code == 1 and obj3['verdict'] == 'NOT CLEAN' and obj3['folder_changed_by_run'] is True)
        code, _ = quiet(sc.main, ['--folder', str(good), '--out', str(good / 'r.txt')])
        check('out inside refused exit2', code == 2 and not (good / 'r.txt').exists())
        code, _ = quiet(sc.main, ['--folder', str(good), '--out', str(root / 'x.txt'), '--json-out', str(good / 'x.json')])
        check('json inside refused exit2 nothing written', code == 2 and not (root / 'x.txt').exists() and not (good / 'x.json').exists())
        out4 = root / 'none.txt'
        code, text = quiet(sc.main, ['--folder', str(good), '--out', str(out4), '--json-out', 'none'])
        check('json none prints line no file', code == 0 and 'JSON_SUMMARY ' in text and not Path(str(out4) + '.json').exists())
        til = make(root, 'til', "print('~~~')\nprint('x')\nprint('~~~')\n")
        rec = sc.capture(til)
        check('fence longer than tildes', sc.fence(rec['stdout']) == '~' * 4)
        # --verify-record
        code, vtext = quiet(sc.main, ['--folder', str(good), '--verify-record', str(out)])
        check('verify-record matches exit0 VERIFIED', code == 0 and 'VERDICT: VERIFIED' in vtext and ('stdout_sha256 recorded=%s fresh=%s MATCH' % (h, h)) in vtext)
        check('verify-record writes nothing', sc.fingerprint(good) == before)
        tampered = root / 'tampered.txt'
        tampered.write_text(txt.replace('verdict: PASSED', 'verdict: FAILED'))
        code, vtext = quiet(sc.main, ['--folder', str(good), '--verify-record', str(tampered)])
        check('verify-record tampered verdict exit1', code == 1 and 'verdict recorded=FAILED fresh=PASSED MISMATCH' in vtext)
        code, vtext = quiet(sc.main, ['--folder', str(good), '--verify-record', str(out), '--out', str(root / 'y.txt')])
        check('verify-record with --out refused exit2', code == 2 and not (root / 'y.txt').exists())
        code, _ = quiet(sc.main, ['--folder', str(good)])
        check('neither --out nor --verify-record exit2', code == 2)
        code, _ = quiet(sc.main, ['--folder', str(good), '--verify-record', str(root / 'missing.txt')])
        check('verify-record missing file exit2', code == 2)
        bare = root / 'bare.txt'
        bare.write_text('# not a record\nverdict: PASSED\n')
        code, _ = quiet(sc.main, ['--folder', str(good), '--verify-record', str(bare)])
        check('verify-record incomplete record exit2', code == 2)
        code, vtext = quiet(sc.main, ['--folder', str(bad), '--verify-record', str(out2)])
        check('verify-record FAILED record verifies exit0', code == 0 and 'VERDICT: VERIFIED' in vtext and 'verdict recorded=FAILED fresh=FAILED MATCH' in vtext)
        # --validate-record (no re-run)
        code, vtext = quiet(sc.main, ['--validate-record', str(out)])
        check('validate-record good exit0 VALID hash matches', code == 0 and 'VERDICT: VALID' in vtext and 'stdout_sha256' in vtext and 'MATCH' in vtext and 'json.verdict' in vtext)
        check('validate-record writes nothing', sc.fingerprint(good) == before)
        tampered_body = root / 'tampered-body.txt'
        tampered_body.write_text(txt.replace('PASS a', 'PASS z'))
        code, vtext = quiet(sc.main, ['--validate-record', str(tampered_body)])
        check('validate-record tampered stdout exit1 INVALID', code == 1 and 'VERDICT: INVALID' in vtext and 'stdout_sha256' in vtext)
        code, vtext = quiet(sc.main, ['--validate-record', str(out4)])
        check('validate-record without json sidecar exit0', code == 0 and 'VERDICT: VALID' in vtext)
        code, _ = quiet(sc.main, ['--validate-record', str(root / 'missing.txt')])
        check('validate-record missing file exit2', code == 2)
        code, _ = quiet(sc.main, ['--validate-record', str(bare)])
        check('validate-record incomplete record exit2', code == 2)
        code, vtext = quiet(sc.main, ['--validate-record', str(out), '--folder', str(good)])
        check('validate-record with --folder refused exit2', code == 2)
        code, vtext = quiet(sc.main, ['--validate-record', str(out), '--verify-record', str(out)])
        check('validate+verify refused exit2', code == 2)
        # --compare-record (new, no re-run)
        out5 = root / 'good2.txt'
        code5, _ = quiet(sc.main, ['--folder', str(good), '--out', str(out5)])
        check('compare fixture second capture ok', code5 == 0 and out5.is_file())
        code, vtext = quiet(sc.main, ['--compare-record', str(out), str(out5)])
        check('compare-record identical exit0 MATCH', code == 0 and 'VERDICT: MATCH' in vtext and 'verdict a=PASSED b=PASSED MATCH' in vtext and 'json.verdict' in vtext)
        check('compare-record writes nothing', sc.fingerprint(good) == before and sc.compare_records(str(out), str(out5))[0] == 0)
        code, vtext = quiet(sc.main, ['--compare-record', str(out), str(out2)])
        check('compare-record differing exit1 DIFFER', code == 1 and 'VERDICT: DIFFER' in vtext and 'verdict a=PASSED b=FAILED MISMATCH' in vtext)
        code, vtext = quiet(sc.main, ['--compare-record', str(out), str(out4)])
        check('compare-record sidecar presence differs exit1', code == 1 and 'json_sidecar presence' in vtext)
        code, _ = quiet(sc.main, ['--compare-record', str(out), str(root / 'missing.txt')])
        check('compare-record missing file exit2', code == 2)
        code, _ = quiet(sc.main, ['--compare-record', str(out), str(bare)])
        check('compare-record incomplete record exit2', code == 2)
        code, _ = quiet(sc.main, ['--compare-record', str(out), str(out5), '--folder', str(good)])
        check('compare-record with --folder refused exit2', code == 2)
        code, _ = quiet(sc.main, ['--compare-record', str(out), str(out5), '--validate-record', str(out)])
        check('compare+validate refused exit2', code == 2)
    print('NOTE throwaway fixtures only; no network, fetch, upload or publish claimed')
    print('NOTE no real checklist folder was run or confirmed here')
    print('--- %d failure(s) ---' % len(FAIL))
    return 1 if FAIL else 0


if __name__ == '__main__':
    sys.exit(main())
