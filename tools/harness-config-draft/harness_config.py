#!/usr/bin/env python3
"""Emit and validate a draft harness config entry. Stdlib only, offline.
Never executes install/run/smoke commands.
Usage:
  python3 harness_config.py --name NAME --install CMD [--run CMD] [--smoke CMD] [--version-cmd CMD] [--json] [--out FILE]
  python3 harness_config.py --validate FILE [--json]
"""
import argparse, json, re, sys
from pathlib import Path

def slugify(name):
    s = re.sub(r'[^a-z0-9]+','-', (name or '').strip().lower()).strip('-')
    s = re.sub(r'-+','-', s)
    return s[:60].strip('-')

def valid_cmd(cmd):
    if not cmd or not isinstance(cmd,str) or not cmd.strip(): return False
    if any(tok in cmd for tok in (';','&&','||','|','`','$(','>','<','\n','\r')): return False
    return True

def build(name, install, run=None, smoke=None, version_cmd=None, notes=None):
    slug = slugify(name or '')
    if not slug: raise ValueError('name must yield a non-empty slug')
    if not valid_cmd(install): raise ValueError('install command empty or contains shell chaining/substitution')
    run = (run or slug).strip()
    if not valid_cmd(run): raise ValueError('run command empty or unsafe')
    smoke = (smoke or (run + ' --help')).strip()
    if not valid_cmd(smoke): raise ValueError('smoke command empty or unsafe')
    return {'name':name.strip(),'slug':slug,'install':install.strip(),'run':run,'smoke_test':smoke,
            'version_cmd':(version_cmd or '').strip() or None,'notes':(notes or '').strip() or None,
            'status':'draft-needs-review'}

def yaml_scalar(v):
    if v is None: return 'null'
    if v is True: return 'true'
    return json.dumps(str(v), ensure_ascii=False)

def to_yaml(e):
    lines=['# DRAFT - review before adding to a harness registry. Not executed.','# Generated offline by harness_config.py']
    for k in ('name','slug','install','run','smoke_test','version_cmd','notes','status'):
        lines.append(f"{k}: {yaml_scalar(e[k])}")
    return '\n'.join(lines)+'\n'

def parse_yaml_lite(text):
    out={}
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith('#'): continue
        m=re.match(r'^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$', line)
        if not m: raise ValueError('unrecognised line: '+line[:40])
        k,v=m.group(1),m.group(2).strip()
        if v=='null': out[k]=None
        elif v=='true': out[k]=True
        elif v=='false': out[k]=False
        elif v.startswith('"'):
            try: out[k]=json.loads(v)
            except Exception as e: raise ValueError('bad quoted value for '+k+': '+str(e))
        else: out[k]=v
    return out

def validate_entry(e):
    errors=[]
    if not isinstance(e,dict): return ['entry must be an object']
    for k in ('name','slug','install','run','smoke_test'):
        if not isinstance(e.get(k),str) or not e.get(k).strip(): errors.append(k+' required and must be a non-empty string')
    if isinstance(e.get('name'),str) and isinstance(e.get('slug'),str) and e['name'].strip():
        if e['slug']!=slugify(e['name']): errors.append('slug %r does not match slugified name %r'%(e['slug'],slugify(e['name'])))
    for k in ('install','run','smoke_test'):
        if isinstance(e.get(k),str) and e[k].strip() and not valid_cmd(e[k]): errors.append(k+' empty or contains shell chaining/substitution')
    for k in ('version_cmd','notes'):
        if e.get(k) is not None and not isinstance(e.get(k),str): errors.append(k+' must be string or null')
    if e.get('status') is not None and e.get('status') not in ('draft-needs-review','accepted'): errors.append('status must be draft-needs-review or accepted')
    return errors

def validate_file(path):
    p=Path(path)
    if not p.is_file(): return {'ok':False,'path':str(p),'errors':['file not found']},2
    try: text=p.read_text(encoding='utf-8')
    except OSError as e: return {'ok':False,'path':str(p),'errors':[str(e)]},2
    try:
        entry=json.loads(text) if p.suffix.lower()=='.json' or text.lstrip().startswith('{') else parse_yaml_lite(text)
    except Exception as e: return {'ok':False,'path':str(p),'errors':['unparseable: '+str(e)]},2
    errors=validate_entry(entry)
    return {'ok':not errors,'path':str(p),'slug':entry.get('slug') if isinstance(entry,dict) else None,'errors':errors},(0 if not errors else 1)

def main(argv=None):
    p=argparse.ArgumentParser(description='Emit a draft harness config entry (YAML by default, or JSON with --json). Never runs the commands. --validate checks an existing draft offline.')
    p.add_argument('--name',help='CLI display name, e.g. "My Tool"')
    p.add_argument('--install',help='Install command line, quoted')
    p.add_argument('--run',default=None,help='Run command (default: slug)')
    p.add_argument('--smoke',default=None,help='Smoke test command (default: "<run> --help")')
    p.add_argument('--version-cmd',default=None,help='Optional version command')
    p.add_argument('--notes',default=None,help='Optional reviewer notes')
    p.add_argument('--json',action='store_true',help='Emit JSON instead of YAML (with --validate, emit JSON verdict)')
    p.add_argument('--out',default=None,help='Write to FILE instead of stdout (refuses overwrite)')
    p.add_argument('--validate',default=None,metavar='FILE',help='Validate existing JSON/YAML draft FILE offline; exit 0 valid, 1 invalid, 2 unreadable/unparseable; cannot combine with --name/--install/--out')
    a=p.parse_args(argv)
    if a.validate:
        if a.name or a.install or a.out or a.run or a.smoke: print('error: --validate cannot combine with generation options',file=sys.stderr); return 2
        res,code=validate_file(a.validate)
        if a.json: print(json.dumps(res,indent=2,sort_keys=True))
        else:
            print(('PASS ' if res['ok'] else 'FAIL ')+res['path']+(' slug='+str(res.get('slug')) if res.get('slug') else ''))
            for e in res['errors']: print('ERROR: '+e)
        return code
    if not a.name or not a.install:
        p.error('--name and --install are required unless --validate is used')
    try: e=build(a.name,a.install,run=a.run,smoke=a.smoke,version_cmd=a.version_cmd,notes=a.notes)
    except ValueError as exc: print(f'error: {exc}',file=sys.stderr); return 2
    text=(json.dumps(e,indent=2,sort_keys=True)+'\n') if a.json else to_yaml(e)
    if a.out:
        out=Path(a.out)
        if out.exists(): print(f'error: refusing to overwrite {out}',file=sys.stderr); return 2
        out.write_text(text,encoding='utf-8'); print(f'wrote {out}')
    else: sys.stdout.write(text)
    return 0

if __name__=='__main__': sys.exit(main())
