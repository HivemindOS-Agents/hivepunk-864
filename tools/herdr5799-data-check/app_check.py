#!/usr/bin/env python3
'''Offline, read-only checker for the herdr-5799 repro-checklist CSV.

Confirms a CSV has exactly 15 repro-checklist rows plus issue 5799 fact
rows. Stdlib only; never writes, fetches or publishes.

Usage:
  python3 app_check.py PATH [--kind-col NAME] [--checklist N] [--facts N]
                           [--checklist-value V ...] [--fact-value V ...]
                           [--require-5799] [--json] [--inspect]
PATH is a CSV file, or a directory holding exactly one .csv file.
--inspect  print header, row count and value counts of low-cardinality
           columns (to find the real kind values); never fails on counts.
--json     print the result as one JSON object.
Exit: 0 ok, 1 count/shape mismatch, 2 usage problem.
'''
import argparse
import csv
import json
import sys
from pathlib import Path

KIND_CANDIDATES = ('kind', 'type', 'row_type', 'section', 'category', 'record_type')
EXPECTED_CHECKLIST = 15
INSPECT_MAX_DISTINCT = 20


class UsageError(Exception):
    pass


def find_csv(path):
    p = Path(path)
    if p.is_dir():
        found = sorted(x for x in p.iterdir() if x.is_file() and x.suffix.lower() == '.csv')
        if len(found) != 1:
            raise UsageError('expected exactly one .csv in %s, found %d' % (p, len(found)))
        return found[0]
    if p.is_file():
        return p
    raise UsageError('no such file or directory: %s' % p)


def load(path):
    with open(path, newline='', encoding='utf-8-sig') as fh:
        reader = csv.DictReader(fh)
        fields = list(reader.fieldnames or [])
        rows = []
        for r in reader:
            vals = [v for v in r.values() if isinstance(v, str)]
            if any(v.strip() for v in vals):
                rows.append(r)
    return fields, rows


def detect_kind_col(fields, kind_col=None):
    lower = {f.strip().lower(): f for f in fields}
    if kind_col:
        if kind_col in fields:
            return kind_col
        if kind_col.strip().lower() in lower:
            return lower[kind_col.strip().lower()]
        raise UsageError('kind column %r not in header %r' % (kind_col, fields))
    for c in KIND_CANDIDATES:
        if c in lower:
            return lower[c]
    return None


def classify(value, checklist_values=None, fact_values=None):
    v = (value or '').strip().lower()
    # Explicit values win for their exact (case-insensitive) value.
    # fact is checked before checklist. Any other value falls through
    # to the default heuristics below, so supplying --fact-value weird
    # does not unclassify ordinary 'fact' rows (and supplying
    # --checklist-value does not unclassify them either).
    if v and fact_values and v in [x.strip().lower() for x in fact_values]:
        return 'fact'
    if v and checklist_values and v in [x.strip().lower() for x in checklist_values]:
        return 'checklist'
    if 'fact' in v:
        return 'fact'
    if 'check' in v or 'repro' in v or 'step' in v:
        return 'checklist'
    return 'other'


def check(path, kind_col=None, checklist=EXPECTED_CHECKLIST, facts=None,
          checklist_values=None, fact_values=None, require_5799=False):
    csv_path = find_csv(path)
    fields, rows = load(csv_path)
    col = detect_kind_col(fields, kind_col)
    problems = []
    counts = {'checklist': 0, 'fact': 0, 'other': 0}
    fact_5799 = 0
    if col is None:
        problems.append('no kind column found (tried %s); use --kind-col' % ', '.join(KIND_CANDIDATES))
    else:
        for r in rows:
            k = classify(r.get(col), checklist_values, fact_values)
            counts[k] += 1
            if k == 'fact' and any('5799' in (v or '') for v in r.values() if isinstance(v, str)):
                fact_5799 += 1
        if counts['checklist'] != checklist:
            problems.append('checklist rows: %d, expected exactly %d' % (counts['checklist'], checklist))
        if facts is None:
            if counts['fact'] < 1:
                problems.append('no issue 5799 fact rows found')
        elif counts['fact'] != facts:
            problems.append('fact rows: %d, expected exactly %d' % (counts['fact'], facts))
        if require_5799 and counts['fact'] != fact_5799:
            problems.append('%d fact row(s) do not mention 5799' % (counts['fact'] - fact_5799))
        if counts['other']:
            problems.append('%d row(s) in column %r are neither checklist nor fact' % (counts['other'], col))
    return {'csv': str(csv_path), 'kind_col': col, 'rows': len(rows), 'counts': counts,
            'fact_rows_mentioning_5799': fact_5799, 'problems': problems, 'ok': not problems}


def inspect(path):
    '''Read-only look at the CSV: header, rows, value counts per low-cardinality column.'''
    csv_path = find_csv(path)
    fields, rows = load(csv_path)
    distinct = {}
    for f in fields:
        tally = {}
        for r in rows:
            v = r.get(f)
            v = v.strip() if isinstance(v, str) else ''
            tally[v] = tally.get(v, 0) + 1
        if len(tally) <= INSPECT_MAX_DISTINCT:
            distinct[f] = tally
    return {'csv': str(csv_path), 'columns': fields, 'rows': len(rows),
            'suggested_kind_col': detect_kind_col(fields), 'low_cardinality': distinct}


def print_inspect(info):
    print('csv=%s rows=%d' % (info['csv'], info['rows']))
    print('columns: %s' % ', '.join(info['columns']))
    print('auto_kind_col: %s' % info['suggested_kind_col'])
    for col, tally in info['low_cardinality'].items():
        items = sorted(tally.items(), key=lambda kv: (-kv[1], kv[0]))
        print('column %r (%d distinct): %s' % (col, len(items), ', '.join('%s=%d' % (k or '<empty>', n) for k, n in items)))


def main(argv=None):
    ap = argparse.ArgumentParser(description='Check herdr-5799 repro-checklist CSV shape (read-only).')
    ap.add_argument('path')
    ap.add_argument('--kind-col', default=None)
    ap.add_argument('--checklist', type=int, default=EXPECTED_CHECKLIST)
    ap.add_argument('--facts', type=int, default=None, help='exact fact row count (default: at least 1)')
    ap.add_argument('--checklist-value', action='append', default=None)
    ap.add_argument('--fact-value', action='append', default=None)
    ap.add_argument('--require-5799', action='store_true', help='every fact row must mention 5799')
    ap.add_argument('--json', action='store_true', help='print the result as one JSON object')
    ap.add_argument('--inspect', action='store_true', help='show header and low-cardinality value counts; no pass/fail')
    a = ap.parse_args(argv)
    try:
        if a.inspect:
            info = inspect(a.path)
            if a.json:
                print(json.dumps(info, sort_keys=True))
            else:
                print_inspect(info)
            return 0
        res = check(a.path, a.kind_col, a.checklist, a.facts, a.checklist_value, a.fact_value, a.require_5799)
    except UsageError as exc:
        print('USAGE: %s' % exc)
        return 2
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        print('USAGE: cannot read CSV: %s' % exc)
        return 2
    if a.json:
        print(json.dumps(res, sort_keys=True))
        return 0 if res['ok'] else 1
    print('csv=%s kind_col=%s rows=%d checklist=%d fact=%d other=%d fact_rows_mentioning_5799=%d' % (
        res['csv'], res['kind_col'], res['rows'], res['counts']['checklist'], res['counts']['fact'],
        res['counts']['other'], res['fact_rows_mentioning_5799']))
    for p in res['problems']:
        print('PROBLEM: %s' % p)
    print('RESULT: %s' % ('OK' if res['ok'] else 'MISMATCH'))
    return 0 if res['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
