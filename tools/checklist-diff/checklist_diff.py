#!/usr/bin/env python3
"""Offline diff for two checklist CSVs. UNTESTED until runner runs self_test.py.

README / usage:
  python3 checklist_diff.py sample_a.csv sample_b.csv
  python3 checklist_diff.py OLD.csv NEW.csv --json
  python3 checklist_diff.py OLD.csv NEW.csv --md -o diff.md
  python3 checklist_diff.py OLD.csv NEW.csv --status-only --json
  python3 checklist_diff.py --help
Inputs need columns: issue_number, repro_id, category, checklist_item, status
Rows are keyed by repro_id (stripped). Reports added (in new only),
removed (in old only) and changed (present in both, any other column
differs, listed per-field as old/new). Duplicate repro_id is an error.
status_transitions lists status changes as 'R-xx: old -> new' strings
(empty when no status field changed). --status-only restricts changed
and status_transitions to the status field only; added/removed are
unaffected. Exit 0 identical, 1 differences found, 2 unreadable/malformed
input (missing file, missing column, duplicate repro_id, unwritable output).
Stdlib only, no network, no publish, no live URL.
Untested: nothing run except via HivemindOS self-test runner.
"""
import csv, io, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
REQUIRED = ('issue_number', 'repro_id', 'category', 'checklist_item', 'status')
FIELDS = ('issue_number', 'category', 'checklist_item', 'status')

def rows_from_text(text):
    r = csv.DictReader(io.StringIO(text, newline=''))
    if r.fieldnames is None:
        raise ValueError('csv has no header')
    miss = [c for c in REQUIRED if c not in r.fieldnames]
    if miss:
        raise ValueError('csv missing columns: ' + ','.join(miss))
    rows = {}
    order = []
    for row in r:
        rid = (row.get('repro_id') or '').strip()
        if not rid:
            raise ValueError('csv has a blank repro_id')
        if rid in rows:
            raise ValueError('duplicate repro_id: ' + rid)
        rows[rid] = {c: (row.get(c) or '') for c in REQUIRED}
        order.append(rid)
    return rows, order

def rows_from_path(p):
    return rows_from_text(Path(p).read_text(encoding='utf-8'))

def diff_rows(old, new, status_only=False):
    fields = ('status',) if status_only else FIELDS
    old_ids = set(old); new_ids = set(new)
    added = sorted(new_ids - old_ids)
    removed = sorted(old_ids - new_ids)
    changed = []
    transitions = []
    for rid in sorted(old_ids & new_ids):
        changes = []
        for f in fields:
            o, n = old[rid][f], new[rid][f]
            if o != n:
                changes.append({'field': f, 'old': o, 'new': n})
        if changes:
            changed.append({'repro_id': rid, 'changes': changes})
            for ch in changes:
                if ch['field'] == 'status':
                    transitions.append('%s: %s -> %s' % (rid, ch['old'], ch['new']))
    identical = not added and not removed and not changed
    return {'old_count': len(old), 'new_count': len(new),
            'added': added, 'removed': removed, 'changed': changed,
            'status_transitions': transitions,
            'added_count': len(added), 'removed_count': len(removed),
            'changed_count': len(changed), 'identical': identical,
            'status_only': status_only}

def diff_texts(a, b, status_only=False):
    old, _ = rows_from_text(a); new, _ = rows_from_text(b)
    return diff_rows(old, new, status_only=status_only)

def render_json(d):
    return json.dumps(d, indent=2) + '\n'

def render_markdown(d):
    lines = ['# Checklist diff', '',
             'Old: %d New: %d Added: %d Removed: %d Changed: %d Identical: %s' % (
                 d['old_count'], d['new_count'], d['added_count'],
                 d['removed_count'], d['changed_count'], d['identical']), '',
             '## Added', '']
    lines += ['- ' + i for i in d['added']] or ['- none']
    lines += ['', '## Removed', '']
    lines += ['- ' + i for i in d['removed']] or ['- none']
    lines += ['', '## Status transitions', '']
    lines += ['- ' + t for t in d.get('status_transitions', [])] or ['- none']
    lines += ['', '## Changed', '', '| repro_id | field | old | new |', '|---|---|---|---|']
    for c in d['changed']:
        for ch in c['changes']:
            lines.append('| %s | %s | %s | %s |' % (c['repro_id'], ch['field'], ch['old'].replace('|', '\\|'), ch['new'].replace('|', '\\|')))
    if not d['changed']:
        lines.append('| - | - | - | - |')
    lines.append('')
    return '\n'.join(lines)

def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    pos = []; out = None; fmt = 'md'; status_only = False; i = 0
    while i < len(args):
        a = args[i]
        if a == '--json':
            fmt = 'json'; i += 1
        elif a == '--md':
            fmt = 'md'; i += 1
        elif a == '--status-only':
            status_only = True; i += 1
        elif a in ('-o', '--out'):
            if i + 1 >= len(args):
                sys.stderr.write('checklist_diff: -o needs a path\n'); return 2
            out = args[i + 1]; i += 2
        elif a in ('-h', '--help'):
            sys.stdout.write(__doc__); return 0
        elif a.startswith('-'):
            sys.stderr.write('checklist_diff: bad argument: %s\n' % a); return 2
        else:
            pos.append(a); i += 1
    if len(pos) != 2:
        sys.stderr.write('checklist_diff: usage: checklist_diff.py OLD.csv NEW.csv [--json|--md] [--status-only] [-o out]\n'); return 2
    try:
        old, _ = rows_from_path(pos[0]); new, _ = rows_from_path(pos[1])
        d = diff_rows(old, new, status_only=status_only)
        text = render_json(d) if fmt == 'json' else render_markdown(d)
        if out:
            Path(out).write_text(text, encoding='utf-8', newline='')
    except (OSError, ValueError) as e:
        sys.stderr.write('checklist_diff: ' + str(e) + '\n'); return 2
    sys.stdout.write(text)
    return 0 if d['identical'] else 1

if __name__ == '__main__':
    sys.exit(main())
