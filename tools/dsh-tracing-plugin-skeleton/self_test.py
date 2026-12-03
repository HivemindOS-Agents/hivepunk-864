#!/usr/bin/env python3
"""Offline self-test for dsh_tracing_plugin.py. Synthetic temp files only."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dsh_tracing_plugin as tp
ROOT = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(ROOT, "dsh_tracing_plugin.py")

def main():
    failures = []
    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok: failures.append(name)
    with tempfile.TemporaryDirectory() as d:
        trace = os.path.join(d, "sub", "trace.jsonl")
        times = iter([1000.0, 1001.0, 1002.0, 1003.0, 1004.0, 1005.0])
        p = tp.TracingPlugin(trace, plugin_name="dsh-tracer", clock=lambda: next(times))
        check("not started initially", p.started is False)
        p.start(); check("started after start", p.started is True)
        p.start(); check("second start idempotent", len(p.events) == 1)
        r = p.handle_event("tool.call", {"tool": "example"})
        check("handle_event seq/state", r["seq"] == 2 and r["state"] == "started")
        p.on_tool_call("search", {"q": "x"}); p.on_tool_result("search", ok=False, detail="bad"); p.stop()
        p.stop(); check("second stop idempotent", len(p.events) == 5)
        records = tp.read_trace(trace)
        check("trace order", [x["event"] for x in records] == ["plugin.start", "tool.call", "tool.call", "tool.result", "plugin.stop"])
        check("trace seq", [x["seq"] for x in records] == [1, 2, 3, 4, 5])
        summary = tp.summarize_records(records)
        check("summary counts", summary["records"] == 5 and summary["states"] == {"started": 4, "stopped": 1} and summary["span_seconds"] == 4.0 and summary["lifecycle"] is True)
        check("summary empty", tp.summarize_records([])["records"] == 0)
        verdict = tp.verify_records(records)
        check("verify valid", verdict["ok"] is True and verdict["summary"] == summary)
        gap = [dict(x) for x in records]; gap[2]["seq"] = 99
        check("verify seq gap", tp.verify_records(gap)["ok"] is False)
        check("verify empty invalid", tp.verify_records([])["ok"] is False)
        check("filter event", [x["seq"] for x in tp.filter_records(records, event="tool.call")] == [2, 3])
        check("filter state", [x["seq"] for x in tp.filter_records(records, state="stopped")] == [5])
        stats = tp.stats_records(records)
        check("stats tools", stats["tools"] == ["example", "search"] and stats["failed"] == 1 and stats["tool_calls"] == 2)
        check("plugin.stats", p.stats() == stats)
        timeline = tp.timeline_records(records)
        check("timeline count/order", len(timeline) == 5 and [x["event"] for x in timeline] == [x["event"] for x in records])
        check("timeline elapsed", [x["elapsed"] for x in timeline] == [0.0, 1.0, 2.0, 3.0, 4.0])
        check("timeline fields", timeline[0] == {"seq": 1, "ts": 1000.0, "elapsed": 0.0, "event": "plugin.start", "state": "started", "plugin": "dsh-tracer"})
        check("timeline last", timeline[-1]["elapsed"] == 4.0 and timeline[-1]["state"] == "stopped")
        check("timeline empty", tp.timeline_records([]) == [])
        check("timeline no-ts elapsed 0", tp.timeline_records([{"seq": 1, "event": "x"}])[0]["elapsed"] == 0.0)
        check("plugin.timeline", p.timeline() == timeline)
        try:
            p.handle_event(""); check("empty event raises", False)
        except ValueError:
            check("empty event raises", True)
        demo = os.path.join(d, "demo.jsonl")
        proc = subprocess.run([sys.executable, SCRIPT, "--trace", demo, "--demo"], capture_output=True, text=True)
        check("CLI demo", proc.returncode == 0 and len(proc.stdout.splitlines()) == 6)
        check("CLI no-mode exits 2", subprocess.run([sys.executable, SCRIPT], capture_output=True).returncode == 2)
        proc2 = subprocess.run([sys.executable, SCRIPT, "--timeline", trace], capture_output=True, text=True)
        check("CLI --timeline exits 0", proc2.returncode == 0)
        tout = [json.loads(l) for l in proc2.stdout.splitlines() if l.strip()]
        check("CLI --timeline matches", tout == tp.timeline_records(tp.read_trace(trace)))
        check("CLI --timeline elapsed", tout and tout[-1]["elapsed"] == 4.0)
        proc3 = subprocess.run([sys.executable, SCRIPT, "--timeline", os.path.join(d, "nope.jsonl")], capture_output=True, text=True)
        check("CLI --timeline missing exits 2 BAD", proc3.returncode == 2 and proc3.stderr.startswith("BAD:"))
        bad = os.path.join(d, "bad.jsonl"); open(bad, "w").write("not json\n")
        check("CLI --timeline bad exits 2", subprocess.run([sys.executable, SCRIPT, "--timeline", bad], capture_output=True).returncode == 2)
        proc4 = subprocess.run([sys.executable, SCRIPT, "--stats", trace], capture_output=True, text=True)
        check("CLI --stats still works", proc4.returncode == 0 and json.loads(proc4.stdout) == stats)
        proc5 = subprocess.run([sys.executable, SCRIPT, "--verify", trace], capture_output=True, text=True)
        check("CLI --verify still works", proc5.returncode == 0 and json.loads(proc5.stdout)["ok"] is True)
    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
