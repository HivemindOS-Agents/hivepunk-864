#!/usr/bin/env python3
"""Offline self-test for dsh_tracing_plugin.py. Synthetic temp files only."""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsh_tracing_plugin as tp  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(ROOT, "dsh_tracing_plugin.py")


def main():
    failures = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failures.append(name)

    with tempfile.TemporaryDirectory() as d:
        trace = os.path.join(d, "sub", "trace.jsonl")
        times = iter([1000.0, 1001.0, 1002.0, 1003.0, 1004.0, 1005.0, 1006.0])
        p = tp.TracingPlugin(trace, plugin_name="dsh-tracer", clock=lambda: next(times))
        check("not started initially", p.started is False)
        p.start()
        check("started after start", p.started is True)
        p.start()
        check("second start idempotent (1 event)", len(p.events) == 1)
        r = p.handle_event("tool.call", {"tool": "example"})
        check("handle_event seq 2", r["seq"] == 2 and r["event"] == "tool.call")
        check("handle_event payload kept", r["payload"]["tool"] == "example")
        check("handle_event schema/plugin", r["schema"] == tp.SCHEMA and r["plugin"] == "dsh-tracer")
        check("handle_event state started", r["state"] == "started")
        p.on_tool_call("search", {"q": "x"})
        p.on_tool_result("search", ok=False, detail="bad")
        p.stop()
        check("not started after stop", p.started is False)
        p.stop()
        check("second stop idempotent (5 events)", len(p.events) == 5)
        records = tp.read_trace(trace)
        check("trace file has 5 records", len(records) == 5)
        check("trace order start..stop", [x["event"] for x in records] == ["plugin.start", "tool.call", "tool.call", "tool.result", "plugin.stop"])
        check("trace seq increasing", [x["seq"] for x in records] == [1, 2, 3, 4, 5])
        check("trace ts from injected clock", records[0]["ts"] == 1000.0 and records[-1]["ts"] == 1004.0)
        check("tool.result payload", records[3]["payload"] == {"tool": "search", "ok": False, "detail": "bad"})
        check("stop record state stopped", records[-1]["state"] == "stopped")

        summary = tp.summarize_records(records)
        check("summary record count", summary["records"] == 5)
        check("summary event counts", summary["events"] == {"plugin.start": 1, "plugin.stop": 1, "tool.call": 2, "tool.result": 1})
        check("summary state counts", summary["states"] == {"started": 4, "stopped": 1})
        check("summary seq range", summary["first_seq"] == 1 and summary["last_seq"] == 5)
        check("summary ts span", summary["first_ts"] == 1000.0 and summary["last_ts"] == 1004.0 and summary["span_seconds"] == 4.0)
        check("summary plugins", summary["plugins"] == ["dsh-tracer"])
        check("summary lifecycle True", summary["lifecycle"] is True)
        check("plugin.summary matches summarize_records", p.summary() == summary)
        empty = tp.summarize_records([])
        check("summary empty records", empty["records"] == 0 and empty["events"] == {} and empty["states"] == {})
        check("summary empty seq/span", empty["first_seq"] == 0 and empty["last_seq"] == 0 and empty["span_seconds"] == 0.0)
        check("summary empty ts None", empty["first_ts"] is None and empty["last_ts"] is None)
        check("summary empty lifecycle False", empty["lifecycle"] is False and empty["plugins"] == [])

        verdict = tp.verify_records(records)
        check("verify valid trace ok", verdict["ok"] is True and verdict["errors"] == [] and verdict["records"] == 5)
        check("verify includes summary", verdict["summary"] == summary)
        check("plugin.verify matches verify_records", p.verify() == verdict)
        v_empty = tp.verify_records([])
        check("verify empty invalid", v_empty["ok"] is False and len(v_empty["errors"]) == 1)
        gap = [dict(x) for x in records]
        gap[2]["seq"] = 99
        v_gap = tp.verify_records(gap)
        check("verify seq gap invalid", v_gap["ok"] is False and any("seq expected" in e for e in v_gap["errors"]))
        regress = [dict(x) for x in records]
        regress[3]["ts"] = 500.0
        v_reg = tp.verify_records(regress)
        check("verify ts regression invalid", v_reg["ok"] is False and any("ts decreased" in e for e in v_reg["errors"]))
        after = [dict(x) for x in records] + [{"schema": tp.SCHEMA, "seq": 6, "ts": 1005.0, "plugin": "dsh-tracer", "event": "tool.call", "state": "stopped", "payload": {}}]
        v_after = tp.verify_records(after)
        check("verify record after stop invalid", v_after["ok"] is False and any("after plugin.stop" in e for e in v_after["errors"]))
        stop_first = [{"schema": tp.SCHEMA, "seq": 1, "ts": 1.0, "plugin": "dsh-tracer", "event": "plugin.stop", "state": "created", "payload": {}}]
        v_stop = tp.verify_records(stop_first)
        check("verify stop before start invalid", v_stop["ok"] is False and any("before plugin.start" in e for e in v_stop["errors"]))
        mixed = [dict(x) for x in records]
        mixed[1]["plugin"] = "other"
        v_mixed = tp.verify_records(mixed)
        check("verify mixed plugins invalid", v_mixed["ok"] is False and any("multiple plugins" in e for e in v_mixed["errors"]))

        f_event = tp.filter_records(records, event="tool.call")
        check("filter by event", [x["seq"] for x in f_event] == [2, 3])
        check("filter by plugin", len(tp.filter_records(records, plugin="dsh-tracer")) == 5)
        check("filter by plugin no match", tp.filter_records(records, plugin="other") == [])
        check("filter by state", [x["seq"] for x in tp.filter_records(records, state="stopped")] == [5])
        check("filter combined", [x["seq"] for x in tp.filter_records(records, event="tool.call", state="started")] == [2, 3])
        check("filter combined no match", tp.filter_records(records, event="tool.call", state="stopped") == [])
        check("filter no criteria keeps all", tp.filter_records(records) == records)
        check("filter empty input", tp.filter_records([]) == [])

        stats = tp.stats_records(records)
        check("stats record count", stats["records"] == 5)
        check("stats event counts", stats["events"] == {"plugin.start": 1, "plugin.stop": 1, "tool.call": 2, "tool.result": 1})
        check("stats tools", stats["tools"] == ["example", "search"])
        check("stats tool call/result counts", stats["tool_calls"] == 2 and stats["tool_results"] == 1)
        check("stats ok/failed", stats["ok"] == 0 and stats["failed"] == 1)
        check("stats payload keys tool.call", stats["payload_keys"]["tool.call"] == {"tool": 2, "arguments": 1})
        check("stats payload keys tool.result", stats["payload_keys"]["tool.result"] == {"tool": 1, "ok": 1, "detail": 1})
        check("stats string tool values", stats["string_values"]["tool"] == ["example", "search"])
        check("stats string detail values", stats["string_values"]["detail"] == ["bad"])
        check("plugin.stats matches stats_records", p.stats() == stats)
        s_empty = tp.stats_records([])
        check("stats empty", s_empty["records"] == 0 and s_empty["tools"] == [] and s_empty["ok"] == 0 and s_empty["failed"] == 0 and s_empty["payload_keys"] == {})
        s_ok = tp.stats_records([{"event": "tool.result", "payload": {"tool": "t", "ok": True}}, {"event": "tool.result", "payload": {"ok": "yes"}}, {"event": "x", "payload": "notadict"}])
        check("stats ok only for bool True", s_ok["ok"] == 1 and s_ok["failed"] == 0)
        check("stats non-dict payload tolerated", s_ok["payload_keys"]["x"] == {})
        many = [{"event": "e", "payload": {"k": "v%02d" % i}} for i in range(25)]
        check("stats string values capped", len(tp.stats_records(many)["string_values"]["k"]) == 20)

        trace2 = os.path.join(d, "ctx.jsonl")
        with tp.TracingPlugin(trace2) as q:
            q.handle_event("inside.ctx")
        rec2 = tp.read_trace(trace2)
        check("context manager start/stop", [x["event"] for x in rec2] == ["plugin.start", "inside.ctx", "plugin.stop"])

        trace3 = os.path.join(d, "pre.jsonl")
        pre = tp.TracingPlugin(trace3)
        rec_pre = pre.handle_event("tool.call", {"tool": "early"})
        check("pre-start event state created", rec_pre["state"] == "created")
        pre.close()
        try:
            pre.handle_event("")
            check("empty event raises ValueError", False)
        except ValueError:
            check("empty event raises ValueError", True)

        demo_trace = os.path.join(d, "demo.jsonl")
        proc = subprocess.run([sys.executable, SCRIPT, "--trace", demo_trace, "--demo"], capture_output=True, text=True)
        check("CLI demo exits 0", proc.returncode == 0)
        out = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
        check("CLI demo prints 6 records", len(out) == 6)
        check("CLI demo lifecycle", out[0]["event"] == "plugin.start" and out[-1]["event"] == "plugin.stop")
        check("CLI demo file matches stdout", tp.read_trace(demo_trace) == out)
        check("CLI demo trace verifies", tp.verify_records(out)["ok"] is True)
        proc2 = subprocess.run([sys.executable, SCRIPT], capture_output=True, text=True)
        check("CLI without --demo exits 2", proc2.returncode == 2)

        proc3 = subprocess.run([sys.executable, SCRIPT, "--summarize", trace], capture_output=True, text=True)
        check("CLI --summarize exits 0", proc3.returncode == 0)
        got = json.loads(proc3.stdout) if proc3.stdout.strip() else {}
        check("CLI --summarize matches summarize_records", got == tp.summarize_records(tp.read_trace(trace)))
        check("CLI --summarize records 5", got.get("records") == 5 and got.get("lifecycle") is True)
        proc4 = subprocess.run([sys.executable, SCRIPT, "--summarize", os.path.join(d, "nope.jsonl")], capture_output=True, text=True)
        check("CLI --summarize missing file exits 2", proc4.returncode == 2)
        check("CLI --summarize missing file prints BAD", proc4.stderr.startswith("BAD:"))

        proc5 = subprocess.run([sys.executable, SCRIPT, "--verify", trace], capture_output=True, text=True)
        check("CLI --verify valid exits 0", proc5.returncode == 0)
        vgot = json.loads(proc5.stdout) if proc5.stdout.strip() else {}
        check("CLI --verify matches verify_records", vgot == tp.verify_records(tp.read_trace(trace)))
        check("CLI --verify ok True", vgot.get("ok") is True)
        bad_path = os.path.join(d, "bad.jsonl")
        with open(bad_path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(gap) + "\nnot json\n")
        proc6 = subprocess.run([sys.executable, SCRIPT, "--verify", bad_path], capture_output=True, text=True)
        check("CLI --verify bad JSON exits 2", proc6.returncode == 2)
        check("CLI --verify bad JSON prints BAD", proc6.stderr.startswith("BAD:"))
        invalid_path = os.path.join(d, "invalid.jsonl")
        with open(invalid_path, "w", encoding="utf-8") as fh:
            for x in gap:
                fh.write(json.dumps(x) + "\n")
        proc7 = subprocess.run([sys.executable, SCRIPT, "--verify", invalid_path], capture_output=True, text=True)
        check("CLI --verify invalid trace exits 1", proc7.returncode == 1)
        vgot7 = json.loads(proc7.stdout) if proc7.stdout.strip() else {}
        check("CLI --verify invalid ok False", vgot7.get("ok") is False and len(vgot7.get("errors", [])) > 0)

        proc8 = subprocess.run([sys.executable, SCRIPT, "--filter", trace, "--event", "tool.call"], capture_output=True, text=True)
        check("CLI --filter exits 0", proc8.returncode == 0)
        fout = [json.loads(line) for line in proc8.stdout.splitlines() if line.strip()]
        check("CLI --filter matches filter_records", fout == tp.filter_records(tp.read_trace(trace), event="tool.call"))
        check("CLI --filter count 2", len(fout) == 2)
        proc9 = subprocess.run([sys.executable, SCRIPT, "--filter", trace, "--filter-state", "stopped"], capture_output=True, text=True)
        fout9 = [json.loads(line) for line in proc9.stdout.splitlines() if line.strip()]
        check("CLI --filter by state", proc9.returncode == 0 and len(fout9) == 1 and fout9[0]["event"] == "plugin.stop")
        proc10 = subprocess.run([sys.executable, SCRIPT, "--filter", trace, "--event", "no.such.event"], capture_output=True, text=True)
        check("CLI --filter no match empty exits 0", proc10.returncode == 0 and proc10.stdout.strip() == "")
        proc11 = subprocess.run([sys.executable, SCRIPT, "--filter", os.path.join(d, "nope.jsonl")], capture_output=True, text=True)
        check("CLI --filter missing file exits 2", proc11.returncode == 2)
        check("CLI --filter missing file prints BAD", proc11.stderr.startswith("BAD:"))
        proc12 = subprocess.run([sys.executable, SCRIPT, "--filter", bad_path], capture_output=True, text=True)
        check("CLI --filter bad JSON exits 2", proc12.returncode == 2)

        proc13 = subprocess.run([sys.executable, SCRIPT, "--stats", trace], capture_output=True, text=True)
        check("CLI --stats exits 0", proc13.returncode == 0)
        sgot = json.loads(proc13.stdout) if proc13.stdout.strip() else {}
        check("CLI --stats matches stats_records", sgot == tp.stats_records(tp.read_trace(trace)))
        check("CLI --stats tools", sgot.get("tools") == ["example", "search"] and sgot.get("failed") == 1)
        proc14 = subprocess.run([sys.executable, SCRIPT, "--stats", os.path.join(d, "nope.jsonl")], capture_output=True, text=True)
        check("CLI --stats missing file exits 2", proc14.returncode == 2)
        check("CLI --stats missing file prints BAD", proc14.stderr.startswith("BAD:"))
        proc15 = subprocess.run([sys.executable, SCRIPT, "--stats", bad_path], capture_output=True, text=True)
        check("CLI --stats bad JSON exits 2", proc15.returncode == 2)

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
