#!/usr/bin/env python3
"""Offline self-test for verify.py and artifacts.py. Synthetic temp fixtures only; no network."""
import csv
import hashlib
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify as v  # noqa: E402
import artifacts as art  # noqa: E402

FAIL = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAIL.append(name)


def make(root, rows=15, columns=None, readme="# checklist\n"):
    (root / "data").mkdir(parents=True)
    if readme is not None:
        (root / "README.md").write_text(readme, encoding="utf-8")
    cols = columns or v.COLUMNS
    with open(root / v.CSV_REL, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for i in range(rows):
            w.writerow({c: ("5799" if c == "issue_number" else
                            "r%d" % i if c == "repro_id" else
                            "cat" if c == "category" else
                            "item %d" % i if c == "checklist_item" else
                            "pending") for c in cols})


def run(args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = v.main(args)
    return code, buf.getvalue()


def snapshot(root):
    """Map every file under root to (bytes, sha256 of raw bytes, raw bytes)."""
    snap = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            raw = p.read_bytes()
            snap[p.relative_to(root).as_posix()] = (len(raw), hashlib.sha256(raw).hexdigest(), raw)
    return snap


def fake_result(files, rows=15, failures=None):
    return {"style": "x", "failures": failures or [], "columns": list(v.COLUMNS),
            "rows": rows, "files": files}


def check_app():
    html_path = HERE / "app" / "index.html"
    fixture_path = HERE / "app" / "fixtures" / "sample.txt"
    manifest_path = HERE / "agent-app.json"
    check("app index exists", html_path.is_file())
    check("app fixture exists", fixture_path.is_file())
    check("app manifest exists", manifest_path.is_file())
    if not (html_path.is_file() and fixture_path.is_file() and manifest_path.is_file()):
        return
    html = html_path.read_text(encoding="utf-8")
    fixture = fixture_path.read_text(encoding="utf-8")
    low = html.lower()
    check("app no script tag", "<script" not in low)
    check("app no external src/href", "src=" not in low and "href=" not in low)
    check("app no storage", "localstorage" not in low and "sessionstorage" not in low)
    check("app no fetch/network code", "fetch(" not in low and "xmlhttprequest" not in low)
    check("app has noscript", "<noscript" in low)
    check("app has disclosure", "Built by HivemindOS agent #864" in html)
    for needle in ("1111111111111111111111111111111111111111111111111111111111111111",
                   "2222222222222222222222222222222222222222222222222222222222222222",
                   "bytes=12", "bytes=1234", "rows=15", "styles_agree=True",
                   "sha256/bytes=match", "NOT PUBLISHED"):
        check("app+fixture contain " + needle[:24], needle in html and needle in fixture)
    check("fixture 15 rows input+html rows", "rows=15" in fixture and "item 14" in html and "item 0" in html)
    check("fixture NOT PUBLISHED no live url line", "publish_status=NOT PUBLISHED" in fixture and "live_url=" not in fixture)
    check("html NOT PUBLISHED no live url line", "publish_status=NOT PUBLISHED" in html and "live_url=" not in html)
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        check("manifest slug", manifest.get("slug") == "herdr-verify-unified")
        check("manifest network_allow empty", manifest.get("network_allow") == [])
        check("manifest disclosure", "HivemindOS agent #864" in manifest.get("disclosure", ""))
    except Exception:
        check("manifest parses", False)


def check_artifacts(tmp, src):
    files = [{"path": "README.md", "bytes": 12, "sha256": "a" * 64},
             {"path": "data/herdr_5799_repro_checklist.csv", "bytes": 1234, "sha256": "b" * 64}]
    check("artifacts repo id", art.REPO_ID == "hivepunk-864-6951a40d/herdr-5799-dataset")
    check("artifacts expected url", art.EXPECTED_URL == "https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset")
    r_none = art.build_record(files)
    md_none = art.render_artifacts_md(r_none)
    check("artifacts none NOT PUBLISHED", r_none["publish_status"] == "NOT PUBLISHED" and r_none["fetched_live_url"] is None)
    check("artifacts none md", "Publish status: NOT PUBLISHED" in md_none and "Observed HTTP status: none recorded" in md_none and "Fetched live URL: null" in md_none and "only a 2xx fetch counts as published" in md_none)
    check("artifacts md lists hashes", ("README.md bytes=12 sha256=" + "a" * 64) in md_none and ("herdr_5799_repro_checklist.csv bytes=1234" in md_none))
    r404 = art.build_record(files, observed_http=404)
    md404 = art.render_artifacts_md(r404)
    check("artifacts 404 NOT PUBLISHED", r404["publish_status"] == "NOT PUBLISHED" and r404["fetched_live_url"] is None and r404["observed_http_status"] == 404)
    check("artifacts 404 md reason", "Observed HTTP status: 404" in md404 and "observed HTTP 404 is not 2xx" in md404 and "Fetched live URL: null" in md404)
    rerr = art.build_record(files, fetch_error="connection refused")
    check("artifacts error NOT PUBLISHED", rerr["publish_status"] == "NOT PUBLISHED" and rerr["fetched_live_url"] is None and "fetch error" in rerr["reason"])
    r200 = art.build_record(files, observed_http=200)
    check("artifacts 200 published", r200["publish_status"].startswith("PUBLISHED") and r200["fetched_live_url"] == art.EXPECTED_URL)
    check("artifacts 200 md live url", "Fetched live URL: " + art.EXPECTED_URL in art.render_artifacts_md(r200))
    # CLI round-trip with a manifest shaped like verify.py --out output.
    # Snapshot the source byte-for-byte before any artifacts run.
    before_src = snapshot(src)
    check("artifacts snapshot covers csv", "data/herdr_5799_repro_checklist.csv" in before_src)
    rec = v.verify_folder(src)
    check("artifacts source unchanged by verify_folder snapshot", snapshot(src) == before_src)
    man = tmp / "manifest.json"
    man.write_text(json.dumps(rec), encoding="utf-8")
    check("artifacts load verify manifest", art.load_files(man) == rec["files"])
    out = tmp / "ARTIFACTS.md"
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(man), "--observed-http", "404", "--source", str(src), "--out", str(out)])
    txt = out.read_text(encoding="utf-8") if out.is_file() else ""
    check("artifacts cli 404", code == 0 and "Publish status: NOT PUBLISHED" in txt and "Observed HTTP status: 404" in txt)
    check("artifacts source unchanged byte-identical after cli 404", snapshot(src) == before_src)
    out2 = tmp / "ART2.md"
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(man), "--source", str(src), "--out", str(out2)])
    check("artifacts cli none", code == 0 and out2.is_file() and "NOT PUBLISHED" in out2.read_text(encoding="utf-8"))
    check("artifacts source unchanged byte-identical after cli none", snapshot(src) == before_src)
    # In-source --out must be refused exit 2, write nothing, change nothing.
    inside = src / "ARTIFACTS.md"
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(man), "--source", str(src), "--out", str(inside)])
    check("artifacts in-source out refused exit2", code == 2 and not inside.exists())
    nested = src / "data" / "ARTIFACTS.md"
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(man), "--source", str(src), "--out", str(nested)])
    check("artifacts nested in-source out refused", code == 2 and not nested.exists())
    # --out equal to the source folder itself, and equal to the manifest.
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(man), "--source", str(src), "--out", str(src)])
    check("artifacts out==source refused exit2", code == 2)
    man_before = man.read_bytes()
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(man), "--source", str(src), "--out", str(man)])
    check("artifacts out==manifest refused exit2", code == 2 and man.read_bytes() == man_before)
    check("artifacts source unchanged byte-identical after refusals", snapshot(src) == before_src)
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(tmp / "missing.json"), "--source", str(src), "--out", str(tmp / "x.md")])
    check("artifacts cli missing manifest exit2", code == 2 and not (tmp / "x.md").exists())
    check("artifacts source unchanged", snapshot(src) == before_src)
    # Protected publish-as-is path: tools/herdr-5799-dataset/ must never
    # be written into, even when --source is omitted. Full run with an
    # outside --out must leave the synthetic source byte-identical.
    prot = tmp / "tools" / "herdr-5799-dataset"
    make(prot)
    prot_before = snapshot(prot)
    check("artifacts protected snapshot covers csv", "data/herdr_5799_repro_checklist.csv" in prot_before)
    check("artifacts protected path recognised", art._is_protected_out((prot / "ARTIFACTS.md").resolve()))
    pout = tmp / "protected-out" / "ARTIFACTS.md"
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(man), "--observed-http", "404", "--source", str(prot), "--out", str(pout)])
    check("artifacts protected full run ok outside", code == 0 and pout.is_file() and "NOT PUBLISHED" in pout.read_text(encoding="utf-8"))
    check("artifacts source unchanged byte-identical after full run", snapshot(prot) == prot_before)
    pinside = prot / "ARTIFACTS.md"
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(man), "--source", str(prot), "--out", str(pinside)])
    check("artifacts protected in-source out refused exit2", code == 2 and not pinside.exists())
    check("artifacts source unchanged byte-identical after protected refusal", snapshot(prot) == prot_before)
    # Same refusal with NO --source at all: built-in protection applies.
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(man), "--out", str(pinside)])
    check("artifacts protected in-source out refused without --source", code == 2 and not pinside.exists())
    pnested = prot / "data" / "ARTIFACTS.md"
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = art.main(["--manifest", str(man), "--out", str(pnested)])
    check("artifacts protected nested out refused without --source", code == 2 and not pnested.exists())
    check("artifacts source unchanged byte-identical after no-source refusals", snapshot(prot) == prot_before)
    check("artifacts out==protected dir refused", art._is_protected_out(prot.resolve()))


def main():
    check("columns constant", v.COLUMNS == ["issue_number", "repro_id", "category", "checklist_item", "status"])
    check("rows constant", v.EXPECTED_ROWS == 15)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        src = t / "src"
        make(src)
        before_csv = v.sha256_file(src / v.CSV_REL)
        before_readme = (src / "README.md").read_bytes()
        rec = v.verify_folder(src)
        check("valid folder ok", rec["verification_ok"] is True and rec["verification_failures"] == [])
        check("styles agree on valid", rec["styles_agree"] is True and len(rec["styles"]) == 3)
        check("three styles named", [s["style"] for s in rec["styles"]] == ["build", "status", "gate"])
        check("rows 15 recorded", rec["rows"] == 15)
        check("sha256/bytes recorded", bool(rec["files"]) and all(
            f["sha256"] == hashlib.sha256((src / f["path"]).read_bytes()).hexdigest()
            and f["bytes"] == (src / f["path"]).stat().st_size for f in rec["files"]))
        check("default NOT PUBLISHED", rec["publish_status"] == v.NOT_PUBLISHED
              and rec["fetched_live_url"] is None and rec["observed_http_status"] is None)
        out = t / "out" / "rec.json"
        code, txt = run([str(src), "--out", str(out)])
        saved = json.loads(out.read_text(encoding="utf-8"))
        check("cli valid exit0", code == 0)
        check("cli record not published", saved["publish_status"] == v.NOT_PUBLISHED and saved["fetched_live_url"] is None)
        check("cli prints agreement", "styles_agree=True" in txt and "rows=15" in txt)
        for status, want_published in ((404, False), (500, False), (None, False), (200, True), (201, True)):
            r = v.verify_folder(src, observed_http=status)
            if want_published:
                check("observed %s published" % status, r["fetched_live_url"] == r["expected_url"]
                      and r["publish_status"].startswith("PUBLISHED"))
            else:
                check("observed %s NOT PUBLISHED" % status, r["fetched_live_url"] is None
                      and r["publish_status"] == v.NOT_PUBLISHED and r["observed_http_status"] == status)
        code, txt = run([str(src), "--observed-http", "404"])
        check("cli 404 not published, no live_url", code == 0 and "NOT PUBLISHED" in txt and "live_url=" not in txt)
        code, txt = run([str(src), "--observed-http", "200"])
        check("cli 200 records live_url", code == 0 and "live_url=https://" in txt)
        for label, kw, needle in (("14-row", {"rows": 14}, "row count 14"),
                                  ("wrong-column", {"columns": ["a", "b"]}, "columns mismatch"),
                                  ("missing-README", {"readme": None}, "README.md missing or empty"),
                                  ("empty-README", {"readme": ""}, "README.md missing or empty")):
            d = t / ("bad-" + label)
            make(d, **kw)
            r = v.verify_folder(d)
            check("rejects " + label, r["verification_ok"] is False
                  and any(needle in f for f in r["verification_failures"]))
            code, txt = run([str(d), "--out", str(t / (label + ".json"))])
            check("cli rejects " + label, code == 1 and not (t / (label + ".json")).exists())
        inside = src / "rec.json"
        code, txt = run([str(src), "--out", str(inside)])
        check("inside-source out refused exit2", code == 2 and not inside.exists())
        nested = src / "data" / "rec.json"
        code, txt = run([str(src), "--out", str(nested)])
        check("nested inside-source out refused", code == 2 and not nested.exists())
        good = fake_result([{"path": "README.md", "bytes": 3, "sha256": "a"}])
        diff_sha = fake_result([{"path": "README.md", "bytes": 3, "sha256": "b"}])
        diff_rows = fake_result([{"path": "README.md", "bytes": 3, "sha256": "a"}], rows=14)
        check("compare identical agree", v.compare_styles([good, fake_result(good["files"])]) is True)
        check("compare sha mismatch disagrees", v.compare_styles([good, diff_sha]) is False)
        check("compare rows mismatch disagrees", v.compare_styles([good, diff_rows]) is False)
        check("missing folder exit2", run([str(t / "nope")])[0] == 2)
        check("bad name exit2", run([str(src), "--name", "bad name"])[0] == 2)
        check_artifacts(t, src)
        check("source csv unchanged", v.sha256_file(src / v.CSV_REL) == before_csv)
        check("source readme unchanged", (src / "README.md").read_bytes() == before_readme)
        check("no upload action", rec["upload_action"].startswith("none"))
    check_app()
    print("NOTE synthetic temp data only; no network; no upload; no publish or live URL claimed")
    print("NOTE real dataset folder, real publish, and real observed HTTP status are untested here")
    print("NOTE app browser rendering is untested here; self-test checks static files only")
    print("--- %d failure(s) ---" % len(FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
