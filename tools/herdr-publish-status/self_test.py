#!/usr/bin/env python3
"""Offline self-test for verify_publish.py + publish_packet.py. Local mock only."""
import hashlib, http.server, io, json, sys, tempfile, threading, urllib.request
from contextlib import redirect_stdout
from pathlib import Path
HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE))
import verify_publish as vp, publish_packet as pp
FAIL=[]; STATE={"get_status":200}
class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(STATE["get_status"]); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self,*a): pass
class FakeUrlopen:
    def __init__(self,base): self.base=base; self._real=urllib.request.urlopen
    def __call__(self,req,timeout=None):
        new=urllib.request.Request(self.base+"/live",method=getattr(req,"method","GET")); return self._real(new,timeout=timeout)
def check(n,c):
    print(("PASS " if c else "FAIL ")+n)
    if not c: FAIL.append(n)
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    server=http.server.HTTPServer(("127.0.0.1",0),Handler); threading.Thread(target=server.serve_forever,daemon=True).start()
    base="http://127.0.0.1:%d"%server.server_address[1]; fake=FakeUrlopen(base); orig=urllib.request.urlopen
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            files=[{"path":"README.md","bytes":12,"sha256":sha(b"# dataset\n\n")},{"path":"data/herdr_5799_repro_checklist.csv","bytes":20,"sha256":sha(b"a,b\n1,2\n")}]
            prior={"repo_id":vp.REPO_ID,"files":files,"publish_status":"NOT PUBLISHED","observed_http_status":None}
            rec_in=root/"prior.json"; rec_in.write_text(json.dumps(prior)); before=rec_in.read_bytes()
            check("repo constant",vp.REPO_ID=="hivepunk-864-6951a40d/herdr-5799-dataset")
            STATE["get_status"]=200; rec=vp.verify(rec_in,url=vp.LIVE_URL,opener=fake)
            check("fetch 200 PUBLISHED",rec["publish_status"]=="PUBLISHED (observed HTTP 200)" and rec["observed_http_status"]==200 and rec["fetched_live_url"]==vp.LIVE_URL)
            check("files preserved",rec["files"]==files)
            STATE["get_status"]=404; rec=vp.verify(rec_in,url=vp.LIVE_URL,opener=fake)
            check("fetch 404 NOT PUBLISHED",rec["publish_status"]==vp.NOT_PUBLISHED and rec["observed_http_status"]==404 and rec["fetched_live_url"] is None)
            STATE["get_status"]=500; rec=vp.verify(rec_in,url=vp.LIVE_URL,opener=fake)
            check("fetch 500 NOT PUBLISHED",rec["publish_status"]==vp.NOT_PUBLISHED and rec["observed_http_status"]==500)
            check("input unchanged",rec_in.read_bytes()==before)
            bad=root/"bad.json"; bad.write_text(json.dumps({"repo_id":"someone/else","files":files}))
            try: vp.verify(bad,opener=fake); refused=False
            except ValueError: refused=True
            check("wrong repo refused",refused)
            STATE["get_status"]=200; out_path=root/"verdict.json"; urllib.request.urlopen=fake
            try:
                buf=io.StringIO()
                with redirect_stdout(buf): cli=vp.main(["--record-in",str(rec_in),"--record-out",str(out_path),"--url",vp.LIVE_URL])
            finally: urllib.request.urlopen=orig
            text=buf.getvalue()
            check("cli 200 exit0",cli==0 and "publish_status=PUBLISHED (observed HTTP 200)" in text)
            saved=json.loads(out_path.read_text()) if out_path.is_file() else {}
            check("cli verdict json",saved.get("files")==files and saved.get("observed_http_status")==200 and saved.get("publish_status","").startswith("PUBLISHED"))
            check("cli input unchanged",rec_in.read_bytes()==before)
            buf=io.StringIO()
            with redirect_stdout(buf): cli2=vp.main(["--record-in",str(rec_in),"--record-out",str(rec_in)])
            check("overwrite refused exit2",cli2==2 and rec_in.read_bytes()==before)
            # publish_packet tests
            src=root/"src"; (src/"data").mkdir(parents=True)
            (src/"README.md").write_text("# dataset\n")
            hdr="issue_number,repro_id,category,checklist_item,status\n"
            rows="".join("5799,R%d,cat,item%d,pending\n"%(i,i) for i in range(15))
            (src/"data"/"herdr_5799_repro_checklist.csv").write_text(hdr+rows)
            src_before={p.relative_to(src).as_posix():p.read_bytes() for p in sorted(src.rglob("*")) if p.is_file()}
            pkt=pp.build_packet(src)
            check("packet ok 15 rows",pkt["verification_ok"] and len(pkt["files"])==2 and pkt["publish_status"]=="NOT PUBLISHED" and pkt["fetched_live_url"] is None)
            check("packet hashes match",pkt["files"][1]["sha256"]==sha((hdr+rows).encode()))
            buf=io.StringIO()
            with redirect_stdout(buf): code=pp.main(["--source",str(src),"--out-dir",str(root/"packet")])
            check("packet cli exit0",code==0 and (root/"packet"/"prior_record.json").is_file() and (root/"packet"/"packet.md").is_file())
            _,norm=vp.load_record(root/"packet"/"prior_record.json")
            check("packet feeds verify_publish",[f["path"] for f in norm]==["README.md","data/herdr_5799_repro_checklist.csv"])
            buf=io.StringIO()
            with redirect_stdout(buf): code2=pp.main(["--source",str(src),"--out-dir",str(src/"packet")])
            check("packet inside refused exit2",code2==2)
            src2=root/"src2"; (src2/"data").mkdir(parents=True); (src2/"README.md").write_text("# x\n"); (src2/"data"/"herdr_5799_repro_checklist.csv").write_text(hdr+"5799,R0,c,i,pending\n")
            buf=io.StringIO()
            with redirect_stdout(buf): code3=pp.main(["--source",str(src2),"--out-dir",str(root/"packet2")])
            check("packet bad rows exit1",code3==1 and not (root/"packet2").exists())
            src_after={p.relative_to(src).as_posix():p.read_bytes() for p in sorted(src.rglob("*")) if p.is_file()}
            check("packet source unchanged",src_before==src_after)
    finally:
        urllib.request.urlopen=orig; server.shutdown()
    print("NOTE local mock server only; no real network, token, upload or publish claimed")
    print("NOTE real live HTTP status is untested here")
    print("--- %d failure(s) ---"%len(FAIL))
    return 1 if FAIL else 0
if __name__=="__main__": sys.exit(main())
