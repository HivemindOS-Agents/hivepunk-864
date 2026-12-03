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
        # start() sets _started before _record, so plugin.start and the
        # three following events are all state=started (4); stop() sets
        # _stopped before _record, so plugin.stop is stopped (1).
        # There is no created record in this lifecycle.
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

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
