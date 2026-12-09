#!/usr/bin/env python3
"""Check USAGE.md documents the hf-publish-dataset flags correctly. Stdlib only."""
import sys
from pathlib import Path

REQUIRED = [
    '--verify-artifacts',
    '--manifest',
    '--fetch-url',
    'HTTP 2xx',
    'live upload is untested',
    'real closed-folder run is untested',
]
MAX_BYTES = 4000


def check_usage(path):
    p = Path(path)
    failures = []
    if not p.is_file():
        return ['USAGE.md missing: %s' % p]
    text = p.read_text(encoding='utf-8')
    if len(text.encode('utf-8')) >= MAX_BYTES:
        failures.append('USAGE.md must be under 4000 characters')
    for needle in REQUIRED:
        if needle not in text:
            failures.append('USAGE.md missing: %s' % needle)
    if 'NOT PUBLISHED' not in text:
        failures.append('USAGE.md missing: NOT PUBLISHED')
    low = text.lower()
    if 'no live url is claimed' not in low and 'no live url is claimed' not in low.replace('  ', ' '):
        if 'no live url is claimed' not in text:
            failures.append('USAGE.md must state no live URL is claimed')
    return failures


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    path = argv[0] if argv else str(Path(__file__).resolve().parent / 'USAGE.md')
    if len(argv) > 1:
        print('usage: check_usage.py [USAGE.md]')
        return 2
    failures = check_usage(path)
    if failures:
        for f in failures:
            print('FAIL ' + f)
        return 1
    print('PASS usage documented: --verify-artifacts --manifest --fetch-url, HTTP 2xx rule, untested statements')
    return 0


if __name__ == '__main__':
    sys.exit(main())
