#!/usr/bin/env python3
"""Self-test for scan_patch_inventory.py. Runs alone in this folder.

Builds a synthetic checkout in a temp dir, runs the scanner library and
CLI against it, and checks counts, function attribution, attention
flagging, and JSON/CSV output. Exits 0 only when every check passes.
No network, no files outside this folder and the temp dir.
"""
import csv
import io
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan_patch_inventory as spi  # noqa: E402


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def main():
    failures = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            failures.append(name)

    with tempfile.TemporaryDirectory() as d:
        write(d, "vllm/attention.py",
              "def paged_attention_forward(x):\n"
              "    # PATCH START: GPU attention side patch\n"
              "    y = x\n"
              "    # PATCH END\n"
              "    return y\n")
        write(d, "vllm/model.py",
              "class Runner:\n"
              "    # [PATCH] unrelated tweak\n"
              "    def step(self):\n"
              "        pass\n")
        write(d, "notes.txt", "PATCH START in a non-code file, must be skipped\n")

        inv = spi.scan_tree(d)
        check("total blocks == 3", inv["total_blocks"] == 3)
        check("files with blocks == 2", inv["files_with_blocks"] == 2)
        check("by_function counts paged_attention_forward == 2",
              inv["by_function"].get("paged_attention_forward") == 2)
        check("by_function counts Runner == 1",
              inv["by_function"].get("Runner") == 1)
        check("attention/gpu blocks flagged == 2",
              inv["attention_gpu_blocks"] == 2)
        check("blocks sorted by file/line",
              [(b["file"], b["line"]) for b in inv["blocks"]] ==
              sorted((b["file"], b["line"]) for b in inv["blocks"]))
        check("start/end kinds present",
              sorted(b["kind"] for b in inv["blocks"]) == ["end", "start", "start"])

        out = os.path.join(d, "inv.json")
        check("CLI json returns 0", spi.main([d, "--out", out]) == 0)
        with open(out, encoding="utf-8") as f:
            loaded = json.load(f)
        check("CLI json round-trips total", loaded["total_blocks"] == 3)
        check("CLI json round-trips by_function",
              loaded["by_function"] == inv["by_function"])

        csv_out = os.path.join(d, "inv.csv")
        check("CLI csv returns 0",
              spi.main([d, "--out", csv_out, "--format", "csv"]) == 0)
        with open(csv_out, encoding="utf-8") as f:
            rows = list(csv.DictReader(io.StringIO(f.read())))
        check("csv has 3 block rows", len(rows) == 3)
        check("csv row carries function", rows[0]["function"] != "")

        check("missing root returns 2",
              spi.main([os.path.join(d, "does-not-exist")]) == 2)

    with tempfile.TemporaryDirectory() as empty:
        inv = spi.scan_tree(empty)
        check("empty tree yields 0 blocks", inv["total_blocks"] == 0)
        check("empty tree yields empty by_function", inv["by_function"] == {})

    print("--- %d failure(s) ---" % len(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
