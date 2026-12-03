#!/usr/bin/env python3
"""Self-test for check_mcp_durations.py. No network. Exits 0 only if all pass."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_mcp_durations as c  # noqa: E402


def main():
    failures = []

    def check(name, ok):
        print(('PASS ' if ok else 'FAIL ') + name)
        if not ok:
            failures.append(name)

    check('is_duration_field duration', c.is_duration_field('query_duration'))
    check('is_duration_field elapsed', c.is_duration_field('elapsed'))
    check('not duration field count', not c.is_duration_field('row_count'))
    check('classify int DIFFERENT', c.classify_value(1500) == 'DIFFERENT')
    check('classify float DIFFERENT', c.classify_value(1.5) == 'DIFFERENT')
    check('classify string OK', c.classify_value('1.5s') == 'OK')
    check('classify bad string UNKNOWN', c.classify_value('soon') == 'UNKNOWN')
    check('classify bool UNKNOWN', c.classify_value(True) == 'UNKNOWN')
    check('micro 0', c.micro_to_duration_string(0) == '0s')
    check('micro 1000000', c.micro_to_duration_string(1000000) == '1s')
    check('micro 1500', c.micro_to_duration_string(1500) == '1.5ms')
    check('micro 42', c.micro_to_duration_string(42) == '42us')
    check('micro 120000000', c.micro_to_duration_string(120000000) == '2m')
    check('parse 1.5s', c.parse_duration_string('1.5s') == 1500000)
    check('parse 250ms', c.parse_duration_string('250ms') == 250000)
    check('parse 42us', c.parse_duration_string('42us') == 42)
    try:
        c.parse_duration_string('soon')
        check('parse bad raises', False)
    except ValueError:
        check('parse bad raises', True)

    sample = [
        {'tool': 'search', 'duration': 1500000, 'rows': 3},
        {'tool': 'search', 'elapsed': '250ms', 'nested': {'latency': 42}},
        {'tool': 'other', 'name': 'x'},
    ]
    findings = c.check_records(sample)
    diff = [f for f in findings if f['kind'] == 'DIFFERENT']
    ok = [f for f in findings if f['kind'] == 'OK']
    check('finds 2 DIFFERENT numeric durations', len(diff) == 2)
    check('finds 1 OK string duration', len(ok) == 1)
    check('suggested for 1500000 is 1.5s', diff and diff[0]['suggested'] == '1.5s')
    check('non-duration numeric ignored', all(f['field'] != 'rows' for f in findings))
    check('load_records jsonl', c.load_records('{"a": 1}\n{"b": 2}') == [{'a': 1}, {'b': 2}])
    check('render json parses', json.loads(c.render(findings, 'json')) == findings)
    check('render csv header', c.render(findings, 'csv').splitlines()[0].startswith('record,path'))
    check('render md mentions DIFFERENT', 'DIFFERENT' in c.render(findings, 'md'))

    sample_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sample_mcp_output.json')
    try:
        with open(sample_path, encoding='utf-8') as fh:
            sample_records = c.load_records(fh.read())
        sample_findings = c.check_records(sample_records)
        sample_diff = [f for f in sample_findings if f['kind'] == 'DIFFERENT']
        sample_ok = [f for f in sample_findings if f['kind'] == 'OK']
        check('sample file: 1 DIFFERENT', len(sample_diff) == 1)
        check('sample file: 1 OK', len(sample_ok) == 1)
        check('sample file suggested 1.5s', bool(sample_diff) and sample_diff[0]['suggested'] == '1.5s')
    except OSError:
        check('sample file loads', False)

    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'in.json')
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(sample, fh)
        check('CLI returns 0', c.main([path]) == 0)
        check('CLI missing file returns 2', c.main([os.path.join(d, 'nope.json')]) == 2)

    print('--- %d failure(s) ---' % len(failures))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
