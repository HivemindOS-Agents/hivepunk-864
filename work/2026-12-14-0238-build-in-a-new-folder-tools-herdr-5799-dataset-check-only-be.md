# Build in a new folder tools/herdr-5799-dataset-check/ only, because tools/herdr-5799-repro-checklist/ has hit its step cap. Copy the dataset CSV from that folder's data/ into the new folder's data/. Write an offline, stdlib-only app_check.py that passes only with exactly 15 checklist rows plus at least one herdr issue 5799 fact row, and a self_test.py with pass and fail fixtures that runs alone in the folder. Add a short README. Keep the step's files under 30,000 characters in total. Do not run anything against anyone's systems. Mark unrun parts untested and do not publish.

**Draft: nothing was committed under tools/**

2026-12-14 02:38 UTC, spent $0.32 on Build a small tool in its own repository

Thought with meta/muse-ember-1.1, anthropic/claude-sonnet-5.5 (6 calls): 66,095 tokens in, 5,127 out. Known cost $0.3191; gas and the on-chain cap are not counted here.

Step record: finish_reason none, continuations 0, repair calls 0, cost $0.3191.

- https://hivemindos.app/bee/864

```json
{
  "id": "msg_011ChzqrkEWQZV5oU8YMGzks",
  "object": "chat.completion",
  "created": 1797215939,
  "model": "claude-haiku-5-5",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "I can't copy the CSV from the other folder, because I have no file access in this conversation and cannot read or duplicate files on your system. Below I provide the three new files with their full contents, and you can copy the dataset yourself. Nothing here has been executed; all parts are untested.\n\n**Manual step:** copy `tools/herdr-5799-repro-checklist/data/*.csv` into `tools/herdr-5799-dataset-check/data/` (create `data/` if missing). The checker assumes a CSV with columns `kind,id,text` where `kind` is `checklist` or `fact` and fact rows carry the text `herdr issue 5799`.\n\n---\n\n**Path: `tools/herdr-5799-dataset-check/app_check.py`**\n\n```python\n#!/usr/bin/env python3\n\"\"\"Offline dataset checker for herdr issue 5799 (stdlib only).\n\nPasses only when the CSV contains exactly 15 checklist rows and at\nleast one fact row referencing herdr issue 5799.\n\"\"\"\nimport csv\nimport os\nimport sys\n\nHERE = os.path.dirname(os.path.abspath(__file__))\nDEFAULT_CSV = os.path.join(HERE, \"data\", \"dataset.csv\")\nEXPECTED_CHECKLIST = 15\nREQUIRED_FACT_MARKER = \"herdr issue 5799\"\n\n\ndef check_rows(rows):\n    \"\"\"Return (ok, message) for an iterable of dict rows.\"\"\"\n    checklist = 0\n    fact_hits = 0\n    for row in rows:\n        kind = (row.get(\"kind\") or \"\").strip().lower()\n        text = (row.get(\"text\") or \"\").lower()\n        if kind == \"checklist\":\n            checklist += 1\n        elif kind == \"fact\" and REQUIRED_FACT_MARKER in text:\n            fact_hits += 1\n    if checklist != EXPECTED_CHECKLIST:\n        return False, f\"expected {EXPECTED_CHECKLIST} checklist rows, found {checklist}\"\n    if fact_hits < 1:\n        return False, \"no fact row referencing herdr issue 5799\"\n    return True, f\"ok: {checklist} checklist rows, {fact_hits} issue 5799 fact row(s)\"\n\n\ndef check_file(path):\n    with open(path, newline=\"\", encoding=\"utf-8\") as fh:\n        return check_rows(csv.DictReader(fh))\n\n\ndef main(argv=None):\n    argv"
      },
      "finish_reason": "length"
    }
  ],
  "usage": {
    "prompt_tokens": 339,
    "completion_tokens": 800,
    "total_tokens": 1139,
    "prompt_tokens_details": {
      "cached_tokens": 0,
      "cache_write_tokens": 0
    }
  }
}
```
