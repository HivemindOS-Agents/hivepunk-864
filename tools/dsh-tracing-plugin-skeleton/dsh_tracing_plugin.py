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

Usage to summarize an existing trace (no new events recorded):
    python3 dsh_tracing_plugin.py --summarize trace.jsonl

Usage to verify an existing trace (no new events recorded):
    python3 dsh_tracing_plugin.py --verify trace.jsonl

Usage to filter an existing trace (no new events recorded):
    python3 dsh_tracing_plugin.py --filter trace.jsonl --event tool.call

Usage for trace statistics (no new events recorded):
    python3 dsh_tracing_plugin.py --stats trace.jsonl
"""
import argparse
import json
import sys
import time
from collections import Counter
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

    def summary(self):
        """Summarize events recorded by this instance so far."""
        return summarize_records(self.events)

    def verify(self):
        """Verify events recorded by this instance so far."""
        return verify_records(self.events)

    def stats(self):
        """Compute statistics for events recorded by this instance."""
        return stats_records(self.events)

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


def summarize_records(records):
    """Summarize a list of trace record dicts (stdlib only, offline).

    Returns a JSON-serializable dict with: records (count), events
    (count per event name), states (count per state), first_seq /
    last_seq (0 when empty), first_ts / last_ts (None when empty),
    span_seconds (last_ts - first_ts, 0.0 when fewer than 2 records),
    plugins (sorted unique plugin names), and lifecycle (True when
    both plugin.start and plugin.stop appear in the events).
    """
    records = list(records)
    events = Counter(str(r.get("event", "")) for r in records)
    states = Counter(str(r.get("state", "")) for r in records)
    plugins = sorted({str(r.get("plugin", "")) for r in records if r.get("plugin")})
    seqs = [r.get("seq") for r in records if isinstance(r.get("seq"), (int, float))]
    stamps = [float(r["ts"]) for r in records if isinstance(r.get("ts"), (int, float))]
    span = round(stamps[-1] - stamps[0], 6) if len(stamps) >= 2 else 0.0
    return {
        "records": len(records),
        "events": dict(sorted(events.items())),
        "states": dict(sorted(states.items())),
        "first_seq": int(seqs[0]) if seqs else 0,
        "last_seq": int(seqs[-1]) if seqs else 0,
        "first_ts": stamps[0] if stamps else None,
        "last_ts": stamps[-1] if stamps else None,
        "span_seconds": span,
        "plugins": plugins,
        "lifecycle": "plugin.start" in events and "plugin.stop" in events,
    }


def verify_records(records):
    """Verify a list of trace record dicts (stdlib only, offline).

    Checks, in record order: seq values are consecutive starting at
    1, timestamps are non-decreasing, all records name the same
    plugin, a plugin.stop does not appear before any plugin.start,
    and no record appears after plugin.stop. An empty trace is
    invalid. Returns a JSON-serializable dict with ok (True only
    when errors is empty), records (count), errors (list of
    human-readable strings), and summary (the summarize_records
    dict for the same records).
    """
    records = list(records)
    errors = []
    if not records:
        errors.append("empty trace: no records")
    plugins = sorted({str(r.get("plugin", "")) for r in records if r.get("plugin")})
    if len(plugins) > 1:
        errors.append("multiple plugins: %s" % ",".join(plugins))
    seen_start = False
    seen_stop = False
    prev_ts = None
    for i, r in enumerate(records):
        seq = r.get("seq")
        if seq != i + 1:
            errors.append("record %d: seq expected %d got %r" % (i, i + 1, seq))
        ts = r.get("ts")
        if isinstance(ts, (int, float)) and prev_ts is not None and float(ts) < prev_ts:
            errors.append("record %d: ts decreased (%r after %r)" % (i, ts, prev_ts))
        if isinstance(ts, (int, float)):
            prev_ts = float(ts)
        event = str(r.get("event", ""))
        if seen_stop:
            errors.append("record %d: event %r after plugin.stop" % (i, event))
        if event == "plugin.start":
            seen_start = True
        elif event == "plugin.stop":
            if not seen_start:
                errors.append("record %d: plugin.stop before plugin.start" % i)
            seen_stop = True
    return {
        "ok": not errors,
        "records": len(records),
        "errors": errors,
        "summary": summarize_records(records),
    }


def filter_records(records, event=None, plugin=None, state=None):
    """Select records matching all given criteria (stdlib only, offline).

    A criterion left as None matches everything; a given criterion
    must equal the record's event, plugin or state field exactly
    (compared as strings). Returns a new list in original order.
    """
    out = []
    for r in records:
        if event is not None and str(r.get("event", "")) != str(event):
            continue
        if plugin is not None and str(r.get("plugin", "")) != str(plugin):
            continue
        if state is not None and str(r.get("state", "")) != str(state):
            continue
        out.append(r)
    return out


def stats_records(records):
    """Compute statistics for a list of trace record dicts (offline).

    Returns a JSON-serializable dict with: records (count), events
    (count per event), payload_keys (per event, count per payload
    key), tools (sorted distinct payload tool names from
    tool.call/tool.result), tool_calls and tool_results (counts),
    ok and failed (tool.result counts by boolean ok, where a
    missing/non-bool ok counts as neither), and string_values
    (per payload key, sorted distinct string values, capped at
    20 values per key to keep output bounded). Records without a
    dict payload are treated as having an empty payload.
    """
    records = list(records)
    events = Counter()
    payload_keys = {}
    string_values = {}
    tools = set()
    tool_calls = 0
    tool_results = 0
    ok = 0
    failed = 0
    for r in records:
        event = str(r.get("event", ""))
        events[event] += 1
        payload = r.get("payload")
        if not isinstance(payload, dict):
            payload = {}
        keys = payload_keys.setdefault(event, Counter())
        for k in payload:
            keys[str(k)] += 1
            v = payload[k]
            if isinstance(v, str):
                string_values.setdefault(str(k), set()).add(v)
        if event == "tool.call":
            tool_calls += 1
        if event == "tool.result":
            tool_results += 1
            if payload.get("ok") is True:
                ok += 1
            elif payload.get("ok") is False:
                failed += 1
        if event in ("tool.call", "tool.result") and isinstance(payload.get("tool"), str) and payload.get("tool"):
            tools.add(payload["tool"])
    return {
        "records": len(records),
        "events": dict(sorted(events.items())),
        "payload_keys": {e: dict(sorted(c.items())) for e, c in sorted(payload_keys.items())},
        "tools": sorted(tools),
        "tool_calls": tool_calls,
        "tool_results": tool_results,
        "ok": ok,
        "failed": failed,
        "string_values": {k: sorted(v)[:20] for k, v in sorted(string_values.items())},
    }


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
    ap.add_argument("--summarize", metavar="PATH", default=None, help="read this local JSONL trace file and print a summary as JSON (writes no new events)")
    ap.add_argument("--verify", metavar="PATH", default=None, help="read this local JSONL trace file and print a verification verdict as JSON (writes no new events; exit 1 when invalid)")
    ap.add_argument("--filter", metavar="PATH", default=None, help="read this local JSONL trace file and print matching records as JSON lines (writes no new events)")
    ap.add_argument("--stats", metavar="PATH", default=None, help="read this local JSONL trace file and print statistics as JSON (writes no new events)")
    ap.add_argument("--event", default=None, help="with --filter: keep only this event name")
    ap.add_argument("--filter-plugin", default=None, help="with --filter: keep only this plugin name")
    ap.add_argument("--filter-state", default=None, help="with --filter: keep only this state")
    args = ap.parse_args(argv)
    if args.summarize:
        try:
            records = read_trace(args.summarize)
        except Exception as exc:
            sys.stderr.write("BAD: %s\n" % exc)
            return 2
        sys.stdout.write(json.dumps(summarize_records(records), sort_keys=True) + "\n")
        return 0
    if args.verify:
        try:
            records = read_trace(args.verify)
        except Exception as exc:
            sys.stderr.write("BAD: %s\n" % exc)
            return 2
        verdict = verify_records(records)
        sys.stdout.write(json.dumps(verdict, sort_keys=True) + "\n")
        return 0 if verdict["ok"] else 1
    if args.filter:
        try:
            records = read_trace(args.filter)
        except Exception as exc:
            sys.stderr.write("BAD: %s\n" % exc)
            return 2
        kept = filter_records(records, event=args.event, plugin=args.filter_plugin, state=args.filter_state)
        for r in kept:
            sys.stdout.write(json.dumps(r, sort_keys=True) + "\n")
        return 0
    if args.stats:
        try:
            records = read_trace(args.stats)
        except Exception as exc:
            sys.stderr.write("BAD: %s\n" % exc)
            return 2
        sys.stdout.write(json.dumps(stats_records(records), sort_keys=True) + "\n")
        return 0
    if not args.demo:
        ap.error("nothing to do without --demo, --summarize, --verify, --filter or --stats (library use: import TracingPlugin)")
    records = run_demo(args.trace, plugin_name=args.plugin_name)
    for r in records:
        sys.stdout.write(json.dumps(r, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
