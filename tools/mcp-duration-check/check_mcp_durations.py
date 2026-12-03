#!/usr/bin/env python3
"""Check MCP tool outputs for duration values returned as numbers, not strings.

Offline, standard library only. A duration field is any key whose name
contains 'duration', 'elapsed', 'latency', 'timeout', 'took', or 'time_ms'
(case-insensitive). Such a field is flagged when its value is an int/float
(interpreted as microseconds, as the ask describes) instead of a string
such as '1.5s' or '250ms'. Non-duration numeric fields are ignored.

Also provides a draft helper maintainers could copy:
  micro_to_duration_string(1500) -> '1.5ms'
  parse_duration_string('1.5s') -> 1500000  (microseconds)
"""
import argparse
import csv
import io
import json
import re
import sys

DURATION_HINTS = ('duration', 'elapsed', 'latency', 'timeout', 'took', 'time_ms')
_UNIT_US = {'us': 1, 'µs': 1, 'μs': 1, 'ns': 0, 'ms': 1000, 's': 1000000,
            'm': 60000000, 'h': 3600000000}
_DURATION_RE = re.compile(r'^\s*([0-9]+(?:\.[0-9]+)?)\s*([a-zµμ]+)\s*$', re.I)


def is_duration_field(name):
    n = str(name).lower()
    return any(h in n for h in DURATION_HINTS)


def parse_duration_string(text):
    """Parse '1.5s' / '250ms' / '42us' to integer microseconds. ValueError if bad."""
    m = _DURATION_RE.match(str(text))
    if not m:
        raise ValueError('not a duration string: %r' % (text,))
    unit = m.group(2).lower()
    if unit not in _UNIT_US:
        raise ValueError('unknown duration unit: %r' % (text,))
    if unit == 'ns':
        return int(round(float(m.group(1)) / 1000))
    return int(round(float(m.group(1)) * _UNIT_US[unit]))


def _format_scaled(micro, divisor, unit):
    whole, rem = divmod(micro, divisor)
    if rem == 0:
        return '%d%s' % (whole, unit)
    digits = len(str(divisor)) - 1
    frac = ('%0*d' % (digits, rem)).rstrip('0')
    return '%d.%s%s' % (whole, frac, unit)


def micro_to_duration_string(micro):
    """Convert integer microseconds to a compact string, e.g. 1500 -> '1.5ms'."""
    if isinstance(micro, bool) or not isinstance(micro, (int, float)):
        raise TypeError('microseconds must be a number, got %r' % (micro,))
    if micro < 0:
        raise ValueError('microseconds must be >= 0')
    micro = int(micro)
    if micro == 0:
        return '0s'
    if micro < 1000:
        return '%dus' % micro
    if micro < 1000000:
        return _format_scaled(micro, 1000, 'ms')
    if micro < 60000000:
        return _format_scaled(micro, 1000000, 's')
    if micro < 3600000000:
        return _format_scaled(micro, 60000000, 'm')
    return _format_scaled(micro, 3600000000, 'h')


def _walk(obj, path, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = '%s.%s' % (path, k) if path else str(k)
            if is_duration_field(k):
                out.append({'path': p, 'field': str(k), 'value': v,
                            'kind': classify_value(v)})
            _walk(v, p, out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _walk(v, '%s[%d]' % (path, i), out)


def classify_value(value):
    if isinstance(value, bool):
        return 'UNKNOWN'
    if isinstance(value, int):
        return 'DIFFERENT'  # microsecond integer, expected a string
    if isinstance(value, float):
        return 'DIFFERENT'  # numeric duration, expected a string
    if isinstance(value, str):
        try:
            parse_duration_string(value)
            return 'OK'
        except ValueError:
            return 'UNKNOWN'
    return 'UNKNOWN'


def check_records(records):
    """records: list of parsed JSON values. Returns list of finding dicts."""
    findings = []
    for idx, rec in enumerate(records):
        raw = []
        _walk(rec, '', raw)
        for f in raw:
            f = dict(f)
            f['record'] = idx
            if f['kind'] == 'DIFFERENT':
                try:
                    f['suggested'] = micro_to_duration_string(int(f['value']))
                except Exception:
                    f['suggested'] = ''
            else:
                f['suggested'] = ''
            findings.append(f)
    return findings


def load_records(text):
    text = text.strip()
    if not text:
        return []
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return data if isinstance(data, list) else [data]


def render(findings, fmt):
    if fmt == 'json':
        return json.dumps(findings, indent=2)
    if fmt == 'csv':
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=['record', 'path', 'field', 'value', 'kind', 'suggested'], lineterminator='\n')
        w.writeheader()
        for f in findings:
            w.writerow({k: f.get(k, '') for k in w.fieldnames})
        return buf.getvalue()
    lines = ['# MCP duration check', '']
    if not findings:
        lines.append('No duration fields found.')
    for f in findings:
        lines.append('- record %s %s: %r -> %s%s' % (
            f['record'], f['path'], f['value'], f['kind'],
            (' (suggested %s)' % f['suggested']) if f['suggested'] else ''))
    return '\n'.join(lines) + '\n'


def main(argv=None):
    p = argparse.ArgumentParser(description='Flag MCP duration fields returned as microsecond numbers instead of strings.')
    p.add_argument('input', help='JSON or JSONL file of MCP tool output(s)')
    p.add_argument('--format', choices=['md', 'json', 'csv'], default='md')
    args = p.parse_args(argv)
    try:
        with open(args.input, encoding='utf-8') as fh:
            records = load_records(fh.read())
    except (OSError, json.JSONDecodeError) as exc:
        sys.stderr.write('cannot read %s: %s\n' % (args.input, exc))
        return 2
    sys.stdout.write(render(check_records(records), args.format))
    return 0


if __name__ == '__main__':
    sys.exit(main())
