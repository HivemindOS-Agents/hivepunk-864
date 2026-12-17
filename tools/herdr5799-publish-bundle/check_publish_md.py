#!/usr/bin/env python3
"""Offline verifier for PUBLISH.md in herdr5799-publish-bundle.
No network, no upload, no token code. Checks that PUBLISH.md lists the
required publish rules tied to publish_check.py: target repo/URL, as-is,
15 rows steps 1-15, 5799 FACT row, FACT/DERIVED/UNKNOWN labels, http(s)
sources, SHA-256 manifest verification, checklist commands, untested mark.
Usage: python3 check_publish_md.py [--md PUBLISH.md]
Exit: 0 PASS, 1 missing items, 2 missing/unreadable file.
"""
import argparse, sys
from pathlib import Path

TARGET_REPO = "hivepunk-864-6951a40d/herdr-5799-dataset"
TARGET_URL = "https://huggingface.co/datasets/hivepunk-864-6951a40d/herdr-5799-dataset"

# (needle, label) — needle matched case-insensitively in the document.
REQUIRED = [
    (TARGET_REPO, "target repo hivepunk-864-6951a40d/herdr-5799-dataset"),
    (TARGET_URL, "target HF URL"),
    ("as-is", "as-is wording"),
    ("dataset.csv", "dataset.csv"),
    ("README.md", "README.md"),
    ("15", "15 checklist rows"),
    ("steps 1-15", "steps 1-15"),
    ("5799", "herdr issue 5799"),
    ("FACT", "FACT label / 5799 FACT row"),
    ("DERIVED", "DERIVED label"),
    ("UNKNOWN", "UNKNOWN label"),
    ("http(s)", "http(s) sources"),
    ("SHA-256", "SHA-256 manifest"),
    ("manifest", "manifest"),
    ("publish_check.py", "publish_check.py validator command"),
    ("check_publish_md.py", "check_publish_md.py verifier command"),
    ("self_test.py", "self_test.py command"),
    ("--verify", "manifest --verify command"),
    ("untested", "untested marking"),
    ("unverified", "unverified marking"),
]

def check_text(text):
    low = text.lower()
    missing = [label for needle, label in REQUIRED if needle.lower() not in low]
    return missing

def check_file(path):
    p = Path(path)
    if not p.is_file():
        return None, f"missing PUBLISH.md: {p}"
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return None, f"unreadable PUBLISH.md: {e}"
    if not text.strip():
        return None, "PUBLISH.md is empty"
    return check_text(text), None

def main(argv=None):
    ap = argparse.ArgumentParser(description="Offline PUBLISH.md verifier (no network)")
    ap.add_argument("--md", default=str(Path(__file__).resolve().parent / "PUBLISH.md"))
    a = ap.parse_args(argv)
    missing, err = check_file(a.md)
    if err:
        print(f"FAIL missing: {err}")
        return 2
    if missing:
        print(f"FAIL validation: PUBLISH.md missing required items: {'; '.join(missing)}")
        return 1
    print(f"PASS PUBLISH.md -> {a.md} target={TARGET_URL} required_items={len(REQUIRED)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
