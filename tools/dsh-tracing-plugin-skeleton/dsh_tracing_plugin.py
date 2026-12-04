#!/usr/bin/env python3
"""Minimal tracing plugin skeleton for DeepSeek Harness (dsh) - offline.

Records plugin lifecycle events to a local JSONL trace file.
Standard library only, no network. Generic lifecycle/event naming;
not a verified dsh plugin API (see README.md).

CLI modes: --demo, --summarize PATH, --verify PATH, --filter PATH,
--stats PATH, --timeline PATH, --export-csv PATH, --anomalies PATH.
Read-only modes write no new events; --export-csv writes only its
--out CSV file.
"""
import argparse
import csv
import io
import json
import sys
import time
from collections import Counter
from pathlib import Path

SCHEMA = "dsh-tracing-plugin/0.1"


class TracingPlugin:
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
        record = {"schema": SCHEMA, "seq": self._seq, "ts": float(self._clock()),
                  "plugin": self.plugin_name, "event": event,
                  "state": "started" if self.started else ("stopped" if self._stopped else "created"),
                  "payload": dict(payload or {})}
        self._open()
        self._fh.write(json.dumps(record, sort_keys=True) + "\n")
        self._fh.flush()
        self.events.append(record)
        return record

    def start(self):
        if self._started:
            return self
        self._started = True
        self._record("plugin.start")
        return self

    def stop(self):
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
        if not event:
            raise ValueError("event name required")
        return self._record(str(event), payload)

    def on_tool_call(self, tool, arguments=None):
        return self.handle_event("tool.call", {"tool": str(tool), "arguments": arguments or {}})

    def on_tool_result(self, tool, ok=True, detail=""):
        return self.handle_event("tool.result", {"tool": str(tool), "ok": bool(ok), "detail": str(detail)})

    def summary(self):
        return summarize_records(self.events)

    def verify(self):
        return verify_records(self.events)

    def stats(self):
        return stats_records(self.events)

    def timeline(self):
        return timeline_records(self.events)

    def export_csv(self):
        return export_csv_records(self.events)

    def anomalies(self):
        return anomalies_records(self.events)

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
    records = list(records)
    events = Counter(str(r.get("event", "")) for r in records)
    states = Counter(str(r.get("state", "")) for r in records)
    plugins = sorted({str(r.get("plugin", "")) for r in records if r.get("plugin")})
    seqs = [r.get("seq") for r in records if isinstance(r.get("seq"), (int, float))]
    stamps = [float(r["ts"]) for r in records if isinstance(r.get("ts"), (int, float))]
    span = round(stamps[-1] - stamps[0], 6) if len(stamps) >= 2 else 0.0
    return {"records": len(records), "events": dict(sorted(events.items())),
            "states": dict(sorted(states.items())),
            "first_seq": int(seqs[0]) if seqs else 0, "last_seq": int(seqs[-1]) if seqs else 0,
            "first_ts": stamps[0] if stamps else None, "last_ts": stamps[-1] if stamps else None,
            "span_seconds": span, "plugins": plugins,
            "lifecycle": "plugin.start" in events and "plugin.stop" in events}


def verify_records(records):
    records = list(records)
    errors = []
    if not records:
        errors.append("empty trace: no records")
    plugins = sorted({str(r.get("plugin", "")) for r in records if r.get("plugin")})
    if len(plugins) > 1:
        errors.append("multiple plugins: %s" % ",".join(plugins))
    seen_start = seen_stop = False
    prev_ts = None
    for i, r in enumerate(records):
        if r.get("seq") != i + 1:
            errors.append("record %d: seq expected %d got %r" % (i, i + 1, r.get("seq")))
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
    return {"ok": not errors, "records": len(records), "errors": errors,
            "summary": summarize_records(records)}


def anomalies_records(records):
    records = list(records)
    out = []
    if not records:
        return [{"index": -1, "seq": None, "event": "", "kind": "empty-trace", "detail": "empty trace: no records"}]
    plugins = sorted({str(r.get("plugin", "")) for r in records if r.get("plugin")})
    if len(plugins) > 1:
        out.append({"index": -1, "seq": None, "event": "", "kind": "multiple-plugins", "detail": ",".join(plugins)})
    seen_start = seen_stop = False
    prev_ts = None
    for i, r in enumerate(records):
        seq = r.get("seq")
        event = str(r.get("event", ""))
        if seq != i + 1:
            out.append({"index": i, "seq": seq, "event": event, "kind": "seq-gap", "detail": "seq expected %d got %r" % (i + 1, seq)})
        ts = r.get("ts")
        if isinstance(ts, (int, float)) and prev_ts is not None and float(ts) < prev_ts:
            out.append({"index": i, "seq": seq, "event": event, "kind": "ts-decrease", "detail": "ts %r after %r" % (ts, prev_ts)})
        if isinstance(ts, (int, float)):
            prev_ts = float(ts)
        if seen_stop:
            out.append({"index": i, "seq": seq, "event": event, "kind": "after-stop", "detail": "event %r after plugin.stop" % event})
        if event == "plugin.start":
            seen_start = True
        elif event == "plugin.stop":
            if not seen_start:
                out.append({"index": i, "seq": seq, "event": event, "kind": "stop-before-start", "detail": "plugin.stop before plugin.start"})
            seen_stop = True
    return out


def filter_records(records, event=None, plugin=None, state=None):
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
    records = list(records)
    events, payload_keys, string_values = Counter(), {}, {}
    tools, tool_calls, tool_results, ok, failed = set(), 0, 0, 0, 0
    for r in records:
        event = str(r.get("event", ""))
        events[event] += 1
        payload = r.get("payload") if isinstance(r.get("payload"), dict) else {}
        keys = payload_keys.setdefault(event, Counter())
        for k in payload:
            keys[str(k)] += 1
            if isinstance(payload[k], str):
                string_values.setdefault(str(k), set()).add(payload[k])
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
    return {"records": len(records), "events": dict(sorted(events.items())),
            "payload_keys": {e: dict(sorted(c.items())) for e, c in sorted(payload_keys.items())},
            "tools": sorted(tools), "tool_calls": tool_calls, "tool_results": tool_results,
            "ok": ok, "failed": failed,
            "string_values": {k: sorted(v)[:20] for k, v in sorted(string_values.items())}}


def timeline_records(records):
    records = list(records)
    first_ts = None
    for r in records:
        if isinstance(r.get("ts"), (int, float)):
            first_ts = float(r["ts"])
            break
    out = []
    for r in records:
        ts = r.get("ts")
        elapsed = round(float(ts) - first_ts, 6) if (first_ts is not None and isinstance(ts, (int, float))) else 0.0
        out.append({"seq": r.get("seq"), "ts": ts, "elapsed": elapsed,
                    "event": str(r.get("event", "")), "state": str(r.get("state", "")),
                    "plugin": str(r.get("plugin", ""))})
    return out


def export_csv_records(records):
    records = list(records)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["seq", "ts", "elapsed", "event", "state", "plugin", "payload"], lineterminator="\n")
    writer.writeheader()
    for item, orig in zip(timeline_records(records), records):
        payload = orig.get("payload") if isinstance(orig.get("payload"), dict) else {}
        writer.writerow({"seq": item["seq"], "ts": item["ts"], "elapsed": item["elapsed"],
                         "event": item["event"], "state": item["state"], "plugin": item["plugin"],
                         "payload": json.dumps(payload, sort_keys=True) if payload else ""})
    return buf.getvalue()


def run_demo(trace_path, plugin_name="dsh-tracer"):
    with TracingPlugin(trace_path, plugin_name=plugin_name) as plugin:
        run_id = plugin.handle_event("run.start", {"demo": True})
        plugin.on_tool_call("example", {"query": "demo"})
        plugin.on_tool_result("example", ok=True, detail="demo result")
        plugin.handle_event("run.end", {"run_seq": run_id["seq"]})
    return read_trace(trace_path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="dsh tracing plugin skeleton - local trace file only.")
    ap.add_argument("--trace", default="dsh_trace.jsonl")
    ap.add_argument("--plugin-name", default="dsh-tracer")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--summarize", metavar="PATH", default=None)
    ap.add_argument("--verify", metavar="PATH", default=None)
    ap.add_argument("--filter", metavar="PATH", default=None)
    ap.add_argument("--stats", metavar="PATH", default=None)
    ap.add_argument("--timeline", metavar="PATH", default=None)
    ap.add_argument("--export-csv", metavar="PATH", default=None, help="read trace and write CSV to --out")
    ap.add_argument("--anomalies", metavar="PATH", default=None)
    ap.add_argument("--out", default=None, help="output CSV path for --export-csv")
    ap.add_argument("--event", default=None)
    ap.add_argument("--filter-plugin", default=None)
    ap.add_argument("--filter-state", default=None)
    args = ap.parse_args(argv)
    if args.export_csv:
        if not args.out:
            ap.error("--export-csv requires --out")
        try:
            records = read_trace(args.export_csv)
        except Exception as exc:
            sys.stderr.write("BAD: %s\n" % exc)
            return 2
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(export_csv_records(records), encoding="utf-8")
        sys.stdout.write("wrote %d rows to %s\n" % (len(records), args.out))
        return 0
    mode = args.summarize or args.verify or args.filter or args.stats or args.timeline or args.anomalies
    if mode:
        try:
            records = read_trace(mode)
        except Exception as exc:
            sys.stderr.write("BAD: %s\n" % exc)
            return 2
        if args.summarize:
            sys.stdout.write(json.dumps(summarize_records(records), sort_keys=True) + "\n")
            return 0
        if args.verify:
            verdict = verify_records(records)
            sys.stdout.write(json.dumps(verdict, sort_keys=True) + "\n")
            return 0 if verdict["ok"] else 1
        if args.anomalies:
            found = anomalies_records(records)
            sys.stdout.write(json.dumps({"ok": not found, "records": len(records), "anomalies": found}, sort_keys=True) + "\n")
            return 0 if not found else 1
        if args.filter:
            for r in filter_records(records, event=args.event, plugin=args.filter_plugin, state=args.filter_state):
                sys.stdout.write(json.dumps(r, sort_keys=True) + "\n")
            return 0
        if args.stats:
            sys.stdout.write(json.dumps(stats_records(records), sort_keys=True) + "\n")
            return 0
        for r in timeline_records(records):
            sys.stdout.write(json.dumps(r, sort_keys=True) + "\n")
        return 0
    if not args.demo:
        ap.error("nothing to do without --demo, --summarize, --verify, --filter, --stats, --timeline, --export-csv or --anomalies")
    for r in run_demo(args.trace, plugin_name=args.plugin_name):
        sys.stdout.write(json.dumps(r, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
