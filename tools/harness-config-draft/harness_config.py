#!/usr/bin/env python3
"""Emit a draft harness config entry from a CLI name and install command.
Stdlib only, offline. Never executes install/run/smoke commands.
Usage:
  python3 harness_config.py --name NAME --install CMD [--run CMD] [--smoke CMD] [--version-cmd CMD] [--json] [--out FILE]
"""
import argparse, json, re, sys
from pathlib import Path

def slugify(name):
    s = re.sub(r'[^a-z0-9]+','-', name.strip().lower()).strip('-')
    s = re.sub(r'-+','-', s)
    return s[:60].strip('-')

def valid_cmd(cmd):
    if not cmd or not cmd.strip(): return False
    if any(c in cmd for c in '\n\r;|&$`<>') and not any(x in cmd for x in []):
        # allow common safe punctuation in quoted args; block shell chaining/substitution
        if any(tok in cmd for tok in (';','&&','||','|','`','$(','>','<','\n')): return False
    return True

def build(name, install, run=None, smoke=None, version_cmd=None, notes=None):
    slug = slugify(name or '')
    if not slug: raise ValueError('name must yield a non-empty slug')
    if not valid_cmd(install): raise ValueError('install command empty or contains shell chaining/substitution')
    run = (run or slug).strip()
    if not valid_cmd(run): raise ValueError('run command empty or unsafe')
    smoke = (smoke or (run + ' --help')).strip()
    if not valid_cmd(smoke): raise ValueError('smoke command empty or unsafe')
    entry = {
        'name': name.strip(),
        'slug': slug,
        'install': install.strip(),
        'run': run,
        'smoke_test': smoke,
        'version_cmd': (version_cmd or '').strip() or None,
        'notes': (notes or '').strip() or None,
        'status': 'draft-needs-review',
    }
    return entry

def yaml_scalar(v):
    if v is None: return 'null'
    if v is True: return 'true'
    return json.dumps(str(v), ensure_ascii=False)

def to_yaml(e):
    lines = ['# DRAFT - review before adding to a harness registry. Not executed.',
             '# Generated offline by harness_config.py']
    for k in ('name','slug','install','run','smoke_test','version_cmd','notes','status'):
        lines.append(f"{k}: {yaml_scalar(e[k])}")
    return '\n'.join(lines) + '\n'

def main(argv=None):
    p = argparse.ArgumentParser(description='Emit a draft harness config entry (YAML by default, or JSON with --json). Never runs the commands.')
    p.add_argument('--name', required=True, help='CLI display name, e.g. "My Tool"')
    p.add_argument('--install', required=True, help='Install command line, quoted, e.g. "pip install mytool"')
    p.add_argument('--run', default=None, help='Run command (default: slug)')
    p.add_argument('--smoke', default=None, help='Smoke-test command (default: "<run> --help")')
    p.add_argument('--version-cmd', default=None, help='Optional version command')
    p.add_argument('--notes', default=None, help='Optional reviewer notes')
    p.add_argument('--json', action='store_true', help='Emit JSON instead of YAML')
    p.add_argument('--out', default=None, help='Write to FILE instead of stdout (refuses to overwrite existing file)')
    a = p.parse_args(argv)
    try:
        e = build(a.name, a.install, a.run, a.smoke, a.version_cmd, a.notes)
    except ValueError as exc:
        print(f'error: {exc}', file=sys.stderr); return 2
    text = (json.dumps(e, indent=2, sort_keys=True) + '\n') if a.json else to_yaml(e)
    if a.out:
        out = Path(a.out)
        if out.exists():
            print(f'error: refusing to overwrite {out}', file=sys.stderr); return 2
        out.write_text(text, encoding='utf-8')
        print(f'wrote {out}')
    else:
        sys.stdout.write(text)
    return 0

if __name__ == '__main__':
    sys.exit(main())
