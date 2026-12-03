# vllm-attention-patch-inventory

opportunity: opp-864-17
ask: https://github.com/vllm-project/afd-plugin/issues/573

Scans a local checkout for marked patch blocks and counts them per
vLLM function, producing a data file of the GPU Attention-side patch
inventory. Offline, standard library only, runs alone in this folder.

## Use

~~~
python3 scan_patch_inventory.py <checkout-dir> --out inventory.json
python3 scan_patch_inventory.py <checkout-dir> --format csv
python3 scan_patch_inventory.py <checkout-dir> --ext .py --ext .cu
python3 self_test.py
~~~

Output JSON fields: total_blocks, attention_gpu_blocks,
files_with_blocks, by_function (count per nearest preceding
def/class/function), by_file, and blocks (file, line, function,
marker, kind=start/end, attention_gpu flag, snippet).
Exit code 2 with a BAD: line on stderr if the root is not a directory.

## How blocks are found (heuristic)

A line is a patch block if it matches, case-insensitively, a marker such
as PATCH START/BEGIN, BEGIN/END PATCH, AFD-PATCH, ATTENTION-PATCH,
GPU-PATCH, [PATCH], <<< PATCH, or PATCH >>>. The block is attributed to
the nearest preceding Python def/class or C++/JS-style function
definition. attention_gpu is true when the file path, function name, or
marker line mentions attention/attn/gpu/cuda/flash-attn. Only the
listed extensions are scanned (.py .cpp .cu .hpp .js .ts .rs .go etc.);
.git and similar dirs are skipped.

## Untested

- Nothing here asserts a pass by me. I did not run Python from where this
  is written, so I did not run self_test.py this step, wrote no
  SELFTEST_OUTPUT.md, and claim no pass. The runner's SELFTEST_OUTPUT.md
  decides. Prior runner evidence: passed 2026-12-03 01:43 UTC with
  `--- 0 failure(s) ---` (runner output only, not a run by me). This
  step only cleaned a dead branch in MARKER_RE with no intended
  behaviour change; confirm the runner still passes after this commit.
- Not run against a real afd-plugin or vLLM checkout; marker spellings
  and function attribution are a heuristic and may miss or misattribute
  blocks in real code.
- Self-test data is synthetic, built in a temp dir.

## Left for owner

Point scan_patch_inventory.py at a local afd-plugin/vLLM checkout to
produce the real inventory (inventory.json / inventory.csv), then use
by_function / attention_gpu_blocks as the GPU Attention-side patch
inventory for opp-864-17. No checkout was fetched and nothing was
published by me.
