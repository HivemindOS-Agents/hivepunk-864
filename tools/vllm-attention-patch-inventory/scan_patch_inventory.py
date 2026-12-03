#!/usr/bin/env python3
"""Inventory marked patch blocks in a local checkout, per vLLM function.

Offline, standard library only. Walks a directory tree, finds comment
markers for patch blocks, attributes each block to the nearest preceding
function/class definition, and counts blocks per function and per file.
Blocks whose file, function, or marker mentions attention/GPU are flagged.
This is a heuristic marker scan: it does not parse full syntax trees and
does not know a project's internal patch conventions beyond MARKER_RE.
"""
import argparse
import csv
import io
import json
import os
import re
import sys

# Patch-block start markers, matched case-insensitively inside a comment or
# on any line. Order matters only for reporting the matched text.
MARKER_RE = re.compile(
    r"(PATCH\s*(?:START|BEGIN|BLOCK)|BEGIN\s+PATCH|END\s+PATCH|PATCH\s*END|"
    r"AFD[-_ ]?PATCH|ATTENTION[-_ ]?PATCH|GPU[-_ ]?PATCH|"
    r"\[\s*PATCH\s*\]|<<<\s*PATCH|PATCH\s*>>>)rand",
    re.IGNORECASE) if False else re.compile(
    r"(PATCH\s*(?:START|BEGIN|BLOCK)|BEGIN\s+PATCH|END\s+PATCH|PATCH\s*END|"
    r"AFD[-_ ]?PATCH|ATTENTION[-_ ]?PATCH|GPU[-_ ]?PATCH|"
    r"\[\s*PATCH\s*\]|<<<\s*PATCH|PATCH\s*>>>)" , re.IGNORECASE)

FUNC_RE = re.compile(
    r"^\s*(?:async\s+def|def|class)\s+([A-Za-z_]\w*)\s*\("
    r"|^\s*(?:async\s+def|def|class)\s+([A-Za-z_]\w*)\s*:" 
    r"|^\s*(?:[\w:<>]+\s+)?([A-Za-z_]\w*)\s*\([^;{]*\)\s*(?:const\s*)?\{"
)
ATTENTION_RE = re.compile(r"attention|attn|gpu|cuda|flash[_-]?attn", re.I)
DEFAULT_EXTS = (".py", ".pyi", ".cpp", ".cc", ".cxx", ".h", ".hpp",
                ".cu", ".cuh", ".js", ".mjs", ".ts", ".tsx", ".rs", ".go")
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".tox"}


def iter_files(root, exts):
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for name in sorted(filenames):
            if name.endswith(exts):
                yield os.path.join(dirpath, name)


def _function_of(line):
    m = FUNC_RE.match(line)
    if not m:
        return None
    return next(g for g in m.groups() if g)


def scan_file(path, root):
    """Return list of block dicts found in one file (may be empty)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except OSError:
        return []
    rel = os.path.relpath(path, root)
    blocks = []
    current_func = "<module>"
    for lineno, line in enumerate(lines, 1):
        func = _function_of(line)
        if func:
            current_func = func
        m = MARKER_RE.search(line)
        if m:
            marker = m.group(0).strip()
            is_end = bool(re.search(r"END|>>>", marker, re.I))
            attention = bool(ATTENTION_RE.search(line) or ATTENTION_RE.search(rel)
                               or ATTENTION_RE.search(current_func))
            blocks.append({
                "file": rel,
                "line": lineno,
                "function": current_func,
                "marker": marker,
                "kind": "end" if is_end else "start",
                "attention_gpu": attention,
                "snippet": line.strip()[:200],
            })
    return blocks


def scan_tree(root, exts=DEFAULT_EXTS):
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        raise ValueError("not a directory: %s" % root)
    blocks = []
    for path in iter_files(root, tuple(exts)):
        blocks.extend(scan_file(path, root))
    blocks.sort(key=lambda b: (b["file"], b["line"]))
    by_function = {}
    by_file = {}
    attention_blocks = 0
    for b in blocks:
        by_function[b["function"]] = by_function.get(b["function"], 0) + 1
        by_file[b["file"]] = by_file.get(b["file"], 0) + 1
        if b["attention_gpu"]:
            attention_blocks += 1
    return {
        "root": root,
        "total_blocks": len(blocks),
        "attention_gpu_blocks": attention_blocks,
        "files_with_blocks": len(by_file),
        "by_function": dict(sorted(by_function.items(), key=lambda kv: (-kv[1], kv[0]))),
        "by_file": dict(sorted(by_file.items())),
        "blocks": blocks,
    }


def inventory_to_csv(inventory):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["file", "line", "function", "marker", "kind", "attention_gpu", "snippet"], lineterminator="\n")
    w.writeheader()
    for b in inventory["blocks"]:
        w.writerow({k: b[k] for k in w.fieldnames})
    return buf.getvalue()


def inventory_to_json(inventory):
    return json.dumps(inventory, indent=2, sort_keys=False) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="Inventory marked patch blocks per function in a local checkout.")
    p.add_argument("root", help="local checkout directory to scan")
    p.add_argument("--out", help="write output to this file instead of stdout")
    p.add_argument("--format", choices=["json", "csv"], default="json")
    p.add_argument("--ext", action="append", dest="exts", help="file extension to include, e.g. .py (repeatable)")
    args = p.parse_args(argv)
    try:
        inv = scan_tree(args.root, tuple(args.exts) if args.exts else DEFAULT_EXTS)
    except ValueError as exc:
        sys.stderr.write("BAD: %s\n" % exc)
        return 2
    text = inventory_to_csv(inv) if args.format == "csv" else inventory_to_json(inv)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
