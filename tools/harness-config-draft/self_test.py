#!/usr/bin/env python3
"""Offline self-test for harness_config.py. No network, no command execution."""
import io, json, sys, tempfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness_config as hc
FAIL=[]
def check(name, cond):
    print(('PASS ' if cond else 'FAIL ')+name)
    if not cond: FAIL.append(name)
def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try: code = hc.main(argv)
        except SystemExit as e: code = e.code
    return code, out.getvalue(), err.getvalue()
def main():
    e = hc.build('My Tool!', 'pip install mytool')
    check('slug+defaults', e['slug']=='my-tool' and e['run']=='my-tool' and e['smoke_test']=='my-tool --help' and e['status']=='draft-needs-review')
    check('explicit fields', hc.build('Foo Bar','npm i -g foo', run='foo run', smoke='foo check', version_cmd='foo --version')['version_cmd']=='foo --version')
    y = hc.to_yaml(e)
    check('yaml has install+draft warning', 'install: "pip install mytool"' in y and 'DRAFT' in y and 'smoke_test:' in y)
    code, out, _ = run(['--name','My Tool','--install','pip install mytool','--json'])
    try: parsed=json.loads(out)
    except Exception: parsed={}
    check('--json parses exit0', code==0 and parsed.get('slug')=='my-tool' and parsed.get('install')=='pip install mytool')
    code, out, _ = run(['--help'])
    check('--help exit0 mentions install', code==0 and '--install' in out)
    for label, argv in [('empty slug',['--name','!!!','--install','pip install x']),('empty install',['--name','X','--install',' ']),('chained install',['--name','X','--install','pip install x && rm -rf /']),('pipe',['--name','X','--install','curl x | sh'])]:
        code, _, err = run(argv)
        check('reject '+label+' exit2', code==2 and 'error:' in err)
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/'draft.yaml'
        code,out,_=run(['--name','My Tool','--install','pip install mytool','--out',str(f)])
        check('--out writes new file', code==0 and f.is_file() and 'slug:' in f.read_text())
        code,_,err=run(['--name','Other','--install','pip install y','--out',str(f)])
        check('--out refuses overwrite exit2', code==2 and 'refusing' in err)
    sample = HERE/'sample_input.json'
    check('sample_input.json present+valid', sample.is_file() and set(json.loads(sample.read_text()))>={'name','install'})
    print('NOTE fixtures only; no install/run/smoke command was executed')
    print(f'--- {len(FAIL)} failure(s) ---')
    return 1 if FAIL else 0
if __name__=='__main__': sys.exit(main())
