#!/usr/bin/env python3
"""Offline self-test for harness_config.py. No network, no command execution."""
import io, json, sys, tempfile
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import harness_config as hc
FAIL=[]
def check(name,cond):
    print(('PASS ' if cond else 'FAIL ')+name)
    if not cond: FAIL.append(name)
def run(argv):
    out,err=io.StringIO(),io.StringIO()
    with redirect_stdout(out),redirect_stderr(err):
        try: code=hc.main(argv)
        except SystemExit as e: code=e.code
    return code,out.getvalue(),err.getvalue()
def main():
    e=hc.build('My Tool!','pip install mytool')
    check('slug+defaults',e['slug']=='my-tool' and e['run']=='my-tool' and e['smoke_test']=='my-tool --help' and e['status']=='draft-needs-review')
    check('explicit fields',hc.build('Foo Bar','npm i -g foo',run='foo run',smoke='foo check',version_cmd='foo --version')['version_cmd']=='foo --version')
    y=hc.to_yaml(e)
    check('yaml has install+draft warning','install: "pip install mytool"' in y and 'DRAFT' in y and 'smoke_test:' in y)
    check('yaml roundtrip parses',hc.parse_yaml_lite(y)=={k:e[k] for k in ('name','slug','install','run','smoke_test','version_cmd','notes','status')})
    check('validate_entry good',hc.validate_entry(e)==[])
    bad=dict(e); bad['slug']='wrong'
    check('validate_entry bad slug',hc.validate_entry(bad)!=[])
    bad2=dict(e); bad2['install']='pip install x && rm -rf /'
    check('validate_entry chained install',hc.validate_entry(bad2)!=[])
    code,out,_=run(['--name','My Tool','--install','pip install mytool','--json'])
    try: parsed=json.loads(out)
    except Exception: parsed={}
    check('--json parses exit0',code==0 and parsed.get('slug')=='my-tool' and parsed.get('install')=='pip install mytool')
    code,out,_=run(['--help'])
    check('--help exit0 mentions install+validate+batch',code==0 and '--install' in out and '--validate' in out and '--batch' in out)
    for label,argv in [('empty slug',['--name','!!!','--install','pip install x']),('empty install',['--name','X','--install',' ']),('chained install',['--name','X','--install','pip install x && rm -rf /']),('pipe',['--name','X','--install','curl x | sh'])]:
        code,_,err=run(argv); check('reject '+label+' exit2',code==2 and 'error:' in err)
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); f=td/'draft.yaml'
        code,out,_=run(['--name','My Tool','--install','pip install mytool','--out',str(f)])
        check('--out writes new file',code==0 and f.is_file() and 'slug:' in f.read_text())
        code,_,err=run(['--name','Other','--install','pip install y','--out',str(f)])
        check('--out refuses overwrite exit2',code==2 and 'refusing' in err)
        code,out,_=run(['--validate',str(f),'--json'])
        try: v=json.loads(out)
        except Exception: v={}
        check('validate yaml PASS exit0 json',code==0 and v.get('ok') is True and v.get('slug')=='my-tool' and v.get('errors')==[])
        jf=td/'draft.json'; jf.write_text(json.dumps(e))
        code,out,_=run(['--validate',str(jf)])
        check('validate json PASS exit0 text',code==0 and 'PASS' in out)
        bf=td/'bad.json'; b=dict(e); b['slug']='nope'; bf.write_text(json.dumps(b))
        code,out,_=run(['--validate',str(bf),'--json'])
        check('validate bad slug exit1 json',code==1 and json.loads(out)['ok'] is False)
        code,out,_=run(['--validate',str(td/'missing.yaml'),'--json'])
        check('validate missing exit2',code==2 and json.loads(out)['ok'] is False)
        code,_,err=run(['--validate',str(f),'--name','X'])
        check('validate+generation refused exit2',code==2 and 'cannot combine' in err)
        # --batch mode
        arr=td/'batch.json'; arr.write_text(json.dumps([{'name':'Alpha Tool','install':'pip install alpha'},{'name':'Beta','install':'npm i -g beta','run':'beta run'}]))
        code,out,err=run(['--batch',str(arr),'--json'])
        try: barr=json.loads(out)
        except Exception: barr=[]
        check('batch json array PASS exit0',code==0 and [x['slug'] for x in barr]==['alpha-tool','beta'] and barr[1]['run']=='beta run' and all(x['status']=='draft-needs-review' for x in barr))
        code,out,_=run(['--batch',str(arr)])
        docs=out.split('---\n')
        check('batch yaml 2 docs exit0',code==0 and len(docs)==2 and 'slug: "alpha-tool"' in docs[0] and 'slug: "beta"' in docs[1])
        jl=td/'batch.jsonl'; jl.write_text(json.dumps({'name':'Gamma','install':'pip install gamma'})+'\n'+json.dumps({'name':'Delta','install':'pip install delta','smoke':'delta ping'})+'\n')
        code,out,_=run(['--batch',str(jl),'--json'])
        try: jrows=json.loads(out)
        except Exception: jrows=[]
        check('batch jsonl PASS exit0 smoke override',code==0 and [x['slug'] for x in jrows]==['gamma','delta'] and jrows[1]['smoke_test']=='delta ping')
        bout=td/'batch_out.yaml'
        code,out,_=run(['--batch',str(arr),'--out',str(bout)])
        check('batch --out writes+counts',code==0 and bout.is_file() and '(2 entries)' in out)
        code,_,err=run(['--batch',str(arr),'--out',str(bout)])
        check('batch --out refuses overwrite exit2',code==2 and 'refusing' in err)
        dup=td/'dup.json'; dup.write_text(json.dumps([{'name':'Alpha Tool','install':'pip install a'},{'name':'Alpha  Tool!','install':'pip install b'}]))
        code,out,err=run(['--batch',str(dup),'--json'])
        check('batch duplicate slug exit2 no stdout',code==2 and out=='' and 'duplicate slug' in err)
        badb=td/'badb.json'; badb.write_text(json.dumps([{'name':'Ok','install':'pip install ok'},{'name':'Bad','install':'curl x | sh'}]))
        code,out,err=run(['--batch',str(badb)])
        check('batch unsafe entry exit2 entry2',code==2 and out=='' and 'entry 2' in err)
        unk=td/'unk.json'; unk.write_text(json.dumps([{'name':'Ok','install':'pip install ok','surprise':1}]))
        code,_,err=run(['--batch',str(unk)])
        check('batch unknown key exit2',code==2 and 'unknown key' in err)
        single=td/'single.json'; single.write_text(json.dumps({'name':'One','install':'pip install one'}))
        code,_,err=run(['--batch',str(single)])
        check('batch single-object json refused exit2',code==2 and 'JSON array or JSONL' in err)
        code,_,err=run(['--batch',str(td/'nope.json')])
        check('batch missing exit2',code==2 and 'not found' in err)
        code,_,err=run(['--batch',str(arr),'--name','X'])
        check('batch+name refused exit2',code==2 and 'cannot combine' in err)
        code,_,err=run(['--batch',str(arr),'--validate',str(arr)])
        check('batch+validate refused exit2',code==2 and 'cannot combine' in err)
    sample=HERE/'sample_input.json'
    check('sample_input.json present+valid',sample.is_file() and set(json.loads(sample.read_text()))>={'name','install'})
    sb=HERE/'sample_batch.json'
    ok=False
    if sb.is_file():
        try: ok=code==0 or len(hc.build_batch(hc.load_batch(sb)))==2
        except Exception: ok=False
    check('sample_batch.json present+2 entries',ok)
    print('NOTE fixtures only; no install/run/smoke command was executed')
    print(f'--- {len(FAIL)} failure(s) ---')
    return 1 if FAIL else 0
if __name__=='__main__': sys.exit(main())
