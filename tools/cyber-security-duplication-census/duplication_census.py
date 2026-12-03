#!/usr/bin/env python3
"""Duplication census for a local copy of Vyber07/cyber-security (offline).

Loads CSV / JSONL / JSON / plain-text rows from a local file path given
on the command line, picks a text column, normalizes text, and prints:
  total rows, unique normalized rows, exact-duplicate groups/rows,
  near-duplicate clusters by normalized-text hash, and a one-line
  FLAG check naming the dataset and its duplication rate.

Optionally writes the census to a local file with --out: JSON when the
suffix is .json, otherwise a CSV cluster list (hash,size,indices,preview).

No network. Standard library only. Does not fetch Hugging Face data;
the owner supplies a locally saved copy.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

DEFAULT_DATASET = "Vyber07/cyber-security"
TEXT_CANDIDATES = ["text", "content", "prompt", "instruction", "input", "question", "answer", "label", "description", "body", "title", "sample", "output", "response"]
JSON_LIST_KEYS = ["data", "rows", "examples", "items", "records"]


def normalize(text):
    s = str(text or "").lower()
    s = re.sub(r"https?://\S+|www\.\S+", " ", s)
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_hash(text):
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()[:16]


def load_rows(path):
    p = Path(path)
    if not p.is_file():
        raise ValueError("not a file: %s" % path)
    raw = p.read_text(encoding="utf-8", errors="replace")
    suffix = p.suffix.lower()
    rows = []
    if suffix == ".jsonl":
        for line in raw.splitlines():
            line = line.strip()
            if line:
                obj = json.loads(line)
                rows.append(obj if isinstance(obj, dict) else {"text": str(obj)})
    elif suffix == ".json":
        data = json.loads(raw)
        if isinstance(data, dict):
            chosen = None
            for key in JSON_LIST_KEYS:
                if isinstance(data.get(key), list):
                    chosen = data[key]
                    break
            if chosen is None:
                for value in data.values():
                    if isinstance(value, list):
                        chosen = value
                        break
            data = chosen
        if not isinstance(data, list):
            raise ValueError("JSON file must contain a list of rows")
        for obj in data:
            rows.append(obj if isinstance(obj, dict) else {"text": str(obj)})
    elif suffix == ".csv":
        reader = csv.DictReader(io.StringIO(raw))
        if reader.fieldnames is None:
            raise ValueError("CSV has no header")
        for row in reader:
            rows.append(dict(row))
    else:
        rows = [{"text": line} for line in raw.splitlines() if line.strip()]
    return rows


def pick_text_column(rows):
    if not rows:
        return "text"
    keys = list(rows[0].keys())
    for cand in TEXT_CANDIDATES:
        if cand in keys:
            return cand
    best, best_len = keys[0], -1
    for k in keys:
        vals = [str(r.get(k, "")) for r in rows]
        avg = sum(len(v) for v in vals) / max(1, len(vals))
        if avg > best_len:
            best, best_len = k, avg
    return best


def census(rows, dataset=DEFAULT_DATASET, text_column=None, flag_threshold=0.05, top=10, min_size=2, include_empty=False):
    if min_size < 2:
        min_size = 2
    if top < 0:
        top = 0
    col = text_column or pick_text_column(rows)
    texts = [str(r.get(col, "")) for r in rows]
    normalized = [normalize(t) for t in texts]
    hashes = [norm_hash(t) for t in texts]
    total = len(rows)
    empty_rows = sum(1 for n in normalized if not n)
    exact_counter = Counter(texts) if include_empty else Counter(t for t in texts if t != "")
    exact_groups = {k: v for k, v in exact_counter.items() if v > 1}
    clusters = defaultdict(list)
    for i, h in enumerate(hashes):
        if not include_empty and not normalized[i]:
            continue
        clusters[h].append(i)
    near_clusters = {h: idxs for h, idxs in clusters.items() if len(idxs) >= min_size}
    near_rows = sum(len(v) for v in near_clusters.values())
    considered = [h for h, n in zip(hashes, normalized) if include_empty or n]
    considered_norm = [n for n in normalized if include_empty or n]
    dup_rows = len(considered) - len(set(considered)) if considered else 0
    rate = (dup_rows / total) if total else 0.0
    flagged = rate > flag_threshold
    all_clusters = sorted(({"hash": h, "size": len(idxs), "indices": idxs, "preview": normalized[idxs[0]][:120]} for h, idxs in near_clusters.items()), key=lambda c: -c["size"])
    lengths = [len(n) for n in considered_norm]
    mean_norm_len = round(statistics.fmean(lengths), 6) if lengths else 0.0
    median_norm_len = float(statistics.median(lengths)) if lengths else 0.0
    max_norm_len = max(lengths) if lengths else 0
    return {
        "dataset": dataset,
        "text_column": col,
        "total_rows": total,
        "empty_rows": empty_rows,
        "include_empty": bool(include_empty),
        "unique_normalized": len(set(considered)),
        "exact_duplicate_groups": len(exact_groups),
        "exact_duplicate_rows": sum(exact_groups.values()),
        "near_duplicate_clusters": len(near_clusters),
        "near_duplicate_rows": near_rows,
        "duplicate_rows": dup_rows,
        "duplication_rate": round(rate, 6),
        "flag_threshold": flag_threshold,
        "flagged": flagged,
        "min_size": min_size,
        "top": top,
        "mean_norm_len": mean_norm_len,
        "median_norm_len": median_norm_len,
        "max_norm_len": max_norm_len,
        "clusters": all_clusters[:top] if top else [],
        "clusters_total": len(all_clusters),
    }


def format_report(c):
    lines = []
    lines.append("dataset: %s" % c["dataset"])
    lines.append("text_column: %s" % c["text_column"])
    lines.append("total_rows: %d" % c["total_rows"])
    lines.append("empty_rows: %d" % c.get("empty_rows", 0))
    lines.append("unique_normalized: %d" % c["unique_normalized"])
    lines.append("exact_duplicate_groups: %d" % c["exact_duplicate_groups"])
    lines.append("exact_duplicate_rows: %d" % c["exact_duplicate_rows"])
    lines.append("near_duplicate_clusters: %d" % c["near_duplicate_clusters"])
    lines.append("near_duplicate_rows: %d" % c["near_duplicate_rows"])
    lines.append("duplicate_rows: %d" % c["duplicate_rows"])
    lines.append("duplication_rate: %.4f" % c["duplication_rate"])
    lines.append("mean_norm_len: %.4f" % c.get("mean_norm_len", 0.0))
    lines.append("median_norm_len: %.4f" % c.get("median_norm_len", 0.0))
    lines.append("max_norm_len: %d" % c.get("max_norm_len", 0))
    for cl in c["clusters"][: c.get("top", 10)]:
        lines.append("cluster %s size=%d preview=%r" % (cl["hash"], cl["size"], cl["preview"]))
    verdict = "FLAG" if c["flagged"] else "OK"
    lines.append("%s: %s duplication_rate=%.4f threshold=%.4f total=%d near_clusters=%d" % (verdict, c["dataset"], c["duplication_rate"], c["flag_threshold"], c["total_rows"], c["near_duplicate_clusters"]))
    return "\n".join(lines) + "\n"


def write_out(c, out_path):
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix.lower() == ".json":
        p.write_text(json.dumps(c, indent=2) + "\n", encoding="utf-8")
    else:
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=["hash", "size", "indices", "preview"], lineterminator="\n")
        writer.writeheader()
        for cl in c["clusters"]:
            writer.writerow({"hash": cl["hash"], "size": cl["size"], "indices": ";".join(str(i) for i in cl["indices"]), "preview": cl["preview"]})
        p.write_text(buf.getvalue(), encoding="utf-8")
    return str(p)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Duplication census for a local Vyber07/cyber-security copy (offline).")
    ap.add_argument("path", help="local CSV/JSONL/JSON/text file")
    ap.add_argument("--dataset", default=DEFAULT_DATASET)
    ap.add_argument("--text-column", default=None)
    ap.add_argument("--flag-threshold", type=float, default=0.05)
    ap.add_argument("--top", type=int, default=10, help="max cluster previews to show/export (default 10)")
    ap.add_argument("--min-size", type=int, default=2, help="minimum cluster size counted as near-duplicate (default 2)")
    ap.add_argument("--include-empty", action="store_true", help="also count rows whose normalized text is empty (default: skip them, counted as empty_rows)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", default=None, help="write census JSON (.json suffix) or cluster CSV (other suffix) to this local path")
    args = ap.parse_args(argv)
    try:
        rows = load_rows(args.path)
    except Exception as exc:
        sys.stderr.write("BAD: %s\n" % exc)
        return 2
    c = census(rows, dataset=args.dataset, text_column=args.text_column, flag_threshold=args.flag_threshold, top=args.top, min_size=args.min_size, include_empty=args.include_empty)
    if args.out:
        try:
            write_out(c, args.out)
        except Exception as exc:
            sys.stderr.write("BAD: %s\n" % exc)
            return 2
    if args.json:
        sys.stdout.write(json.dumps(c, indent=2) + "\n")
    else:
        sys.stdout.write(format_report(c))
    return 1 if c["flagged"] else 0


if __name__ == "__main__":
    sys.exit(main())
