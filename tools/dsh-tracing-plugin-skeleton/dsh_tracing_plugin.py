#!/usr/bin/env python3
"""Minimal tracing plugin skeleton for DeepSeek Harness (dsh) — offline.

Records plugin lifecycle events to a local JSONL trace file.
Standard library only, no network. This is a skeleton following a
generic lifecycle/event naming convention; it is not a verified dsh
plugin API (see README.md).

Usage as a library:
    from dsh_tracing_plugin import TracingPlugin
    with TracingPlugin("trace.jsonl", plugin_name="dsh-tracer") as p:
        p.handle_event("tool.call", {"tool": "example"})

Usage as a demo CLI:
    python3 dsh_tracing_plugin.py --trace trace.jsonl --demo
"""
import argparse
import json
import sys
import time
from pathlib import Path

SCHEMA = "dsh-tracing-plugin/0.1"


class TracingPlugin:
    """Record lifecycle events to a local JSONL trace file."""

    def __init__(self, trace_path, plugin_name="dsh-tracer", clock=None):
        self.trace_path = Path(trace_path)
        self.plugin_name = plugin_name
        self._clock = clock or time.time
        self._seq = 0
        self._started = False
        self._stopped = False
        self._fh = None
        self.events = []

    @property
    def started(self):
        return self._started and not self._stopped

    def _open(self):
        if self._fh is None:
            self.trace_path.parent.mkdir(parents=True, exist_ok=True)
            self._fh = open(self.trace_path, "a", encoding="utf-8")

    def _record(self, event, payload=None):
        self._seq += 1
        record = {
            "schema": SCHEMA,
            "seq": self._seq,
            "ts": float(self._clock()),
            "plugin": self.plugin_name,
            "event": event,
            "state": "started" if self.started else ("stopped" if self._stopped else "created"),
            "payload": dict(payload or {}),
        }
        self._open()
        self._fh.write(json.dumps(record, sort_keys=True) + "\n")
        self._fh.flush()
        self.events.append(record)
        return record

    def start(self):
        """Begin tracing. Idempotent: a second call records nothing."""
        if self._started:
            return self
        self._started = True
        self._record("plugin.start")
        return self

    def stop(self):
        """Stop tracing. Idempotent: a second call records nothing."""
        if self._stopped:
            return self
        self._stopped = True
        self._record("plugin.stop")
        self.close()
        return self

    def close(self):
        if self._fh is not None:
            self._fh.close()
            self._fh = None

    def handle_event(self, event, payload=None):
        """Record one arbitrary plugin event (e.g. tool.call)."""
        if not event:
            raise ValueError("event name required")
        return self._record(str(event), payload)

    def on_tool_call(self, tool, arguments=None):
        return self.handle_event("tool.call", {"tool": str(tool), "arguments": arguments or {}})

    def on_tool_result(self, tool, ok=True, detail=""):
        return self.handle_event("tool.result", {"tool": str(tool), "ok": bool(ok), "detail": str(detail)})

    def __enter__(self):
        return self.start()

    def __exit__(self, exc_type, exc, tb):
        self.stop()
        return False


def read_trace(path):
    records = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def run_demo(trace_path, plugin_name="dsh-tracer"):
    with TracingPlugin(trace_path, plugin_name=plugin_name) as plugin:
        run_id = plugin.handle_event("run.start", {"demo": True})
        plugin.on_tool_call("example", {"query": "demo"})
        plugin.on_tool_result("example", ok=True, detail="demo result")
        plugin.handle_event("run.end", {"run_seq": run_id["seq"]})
    return read_trace(trace_path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="DeepSeek Harness (dsh) tracing plugin skeleton — local trace file only.")
    ap.add_argument("--trace", default="dsh_trace.jsonl", help="local JSONL trace file to append to")
    ap.add_argument("--plugin-name", default="dsh-tracer")
    ap.add_argument("--demo", action="store_true", help="write a small demo lifecycle trace")
    args = ap.parse_args(argv)
    if not args.demo:
        ap.error("nothing to do without --demo (library use: import TracingPlugin)")
    records = run_demo(args.trace, plugin_name=args.plugin_name)
    for r in records:
        sys.stdout.write(json.dumps(r, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
