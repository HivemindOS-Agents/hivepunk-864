#!/usr/bin/env python3
'''Generate a CSV dataset for herdr issue 5799 from embedded fetched facts.

One row per repro-checklist item (R-01..R-15), with issue-level fields
repeated on each row. Offline, standard library only; it reads no other
file unless --check is given a local CSV path, and makes no network calls.

The issue facts were fetched 2026-12-01 from the source URL below via a
paid x402 GitHub-issues search; the checklist items mirror the repro
checklist and are embedded here so this tool runs alone in its folder.

Row output is byte-identical to earlier versions. The tool validates what
it emits: validate_rows() runs inside rows_to_csv()/write_csv(), and
--check re-validates an already-written CSV. Failures are reported as one
reason per line on stderr with exit status 1.
'''
import argparse
import csv
import io
import sys

ISSUE = {
    'issue_number': '5799',
    'title': 'Copilot sidebar shows idle during work',
    'state': 'open',
    'url': 'https://github.com/herdrdev/herdr/issues/5799',
    'author': 'KevInTheCloud5617',
    'labels': 'bug;windows;p2;agent-detection;triaged',
    'comments': '9',
    'created_at': '2026-11-04T13:31:12Z',
    'updated_at': '2026-11-30T20:14:49Z',
    'source': 'https://github.com/herdrdev/herdr/issues/5799',
}

ISSUE_FIELDS = ['issue_number', 'title', 'state', 'url', 'author', 'labels',
                'comments', 'created_at', 'updated_at', 'source']

# (repro_id, category, checklist_item, status) -- all missing per checklist.
REPRO_ITEMS = [
    ('R-01', 'Environment', 'herdr version and build and install source', 'missing'),
    ('R-02', 'Environment', 'OS and shell and terminal name and version', 'missing'),
    ('R-03', 'Environment', 'Copilot model and mode and auth type without tokens', 'missing'),
    ('R-04', 'Environment', 'Config files in use sanitized paths only no secrets', 'missing'),
    ('R-05', 'Work in progress', 'Actual task or prompt given to Copilot verbatim', 'missing'),
    ('R-06', 'Work in progress', 'Start time with timezone and when idle first observed', 'missing'),
    ('R-07', 'Work in progress', 'Output or file changes expected during that window', 'missing'),
    ('R-08', 'Evidence', 'Logs relevant excerpt with timestamps sanitized', 'missing'),
    ('R-09', 'Evidence', 'How idle was determined status label or UI or process state', 'missing'),
    ('R-10', 'Evidence', 'Screenshot or recording or note that none exists', 'missing'),
    ('R-11', 'Reproduction attempt', 'Exact steps to reproduce in order from clean state', 'missing'),
    ('R-12', 'Reproduction attempt', 'Expected behaviour versus observed behaviour separately', 'missing'),
    ('R-13', 'Reproduction attempt', 'Frequency always or sometimes or once and follow-up runs', 'missing'),
    ('R-14', 'Reproduction attempt', 'Whether second machine or user or session shows same', 'missing'),
    ('R-15', 'Close-out', 'What rules out benign explanation or not checked', 'missing'),
]

FIELDNAMES = ISSUE_FIELDS + ['repro_id', 'category', 'checklist_item', 'status']

EXPECTED_IDS = ['R-%02d' % n for n in range(1, 16)]

KNOWN_CATEGORIES = ('Environment', 'Work in progress', 'Evidence',
                    'Reproduction attempt', 'Close-out')
KNOWN_STATUSES = ('missing', 'provided', 'not-applicable')


class DatasetError(ValueError):
    '''Validation failure. .problems holds one reason per entry.'''

    def __init__(self, problems):
        self.problems = list(problems)
        ValueError.__init__(
            self, 'dataset validation failed: ' + '; '.join(self.problems))


def build_rows():
    rows = []
    for repro_id, category, item, status in REPRO_ITEMS:
        row = dict(ISSUE)
        row.update({'repro_id': repro_id, 'category': category,
                    'checklist_item': item, 'status': status})
        rows.append(row)
    return rows


def validate_rows(rows):
    '''Raise DatasetError (a ValueError) if rows do not match the checklist.

    Checks: exact id set and order, exact column order, known category and
    status, non-empty item text, and issue-level fields equal to the
    embedded fetched facts.
    '''
    problems = []
    ids = [r.get('repro_id') for r in rows]
    if ids != EXPECTED_IDS:
        problems.append('repro ids must be %s in order, got %s'
                        % (EXPECTED_IDS, ids))
    for r in rows:
        rid = r.get('repro_id', '?')
        if list(r.keys()) != FIELDNAMES:
            problems.append('%s: columns %s != %s'
                            % (rid, list(r.keys()), FIELDNAMES))
        if r.get('category') not in KNOWN_CATEGORIES:
            problems.append('%s: unknown category %r' % (rid, r.get('category')))
        if r.get('status') not in KNOWN_STATUSES:
            problems.append('%s: unknown status %r' % (rid, r.get('status')))
        if not (r.get('checklist_item') or '').strip():
            problems.append('%s: empty checklist_item' % rid)
        for key in ISSUE_FIELDS:
            if r.get(key) != ISSUE[key]:
                problems.append('%s: %s is %r, expected %r'
                                % (rid, key, r.get(key), ISSUE[key]))
    if problems:
        raise DatasetError(problems)
    return True


def rows_to_csv(rows):
    validate_rows(rows)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDNAMES, lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def write_csv(path, rows=None):
    # Validation happens inside rows_to_csv, before the file is opened.
    text = rows_to_csv(build_rows() if rows is None else rows)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    return text


def _report(problems):
    '''Print one reason per line on stderr.'''
    for p in problems:
        sys.stderr.write('BAD: %s\n' % p)


def check_csv(path):
    '''Validate an existing CSV file against the embedded facts. 0 or 1.'''
    try:
        with open(path, encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            header = reader.fieldnames or []
            rows = list(reader)
    except OSError as exc:
        _report(['cannot read %s: %s' % (path, exc)])
        return 1
    except (UnicodeDecodeError, csv.Error) as exc:
        _report(['cannot parse %s as UTF-8 CSV: %s' % (path, exc)])
        return 1
    if header != FIELDNAMES:
        _report(['header %s != expected %s' % (header, FIELDNAMES)])
        return 1
    try:
        validate_rows(rows)
    except DatasetError as exc:
        _report(exc.problems)
        return 1
    print('OK: %d rows validated against the embedded issue facts' % len(rows))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Generate or validate the CSV dataset for herdr issue 5799.')
    parser.add_argument('--out', help='write CSV to this file instead of stdout')
    parser.add_argument('--check', metavar='CSV',
                        help='validate an existing CSV and exit')
    args = parser.parse_args(argv)
    if args.check:
        return check_csv(args.check)
    try:
        text = rows_to_csv(build_rows())
    except DatasetError as exc:
        _report(exc.problems)
        return 1
    if args.out:
        with open(args.out, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
