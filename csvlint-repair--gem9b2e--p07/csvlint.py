#!/usr/bin/env python3
"""CSVLint & Repair (Batch 2 P07 - Real-Demand C-Class Tool)
Malformed CSV/TSV delimiter sniffer, ragged-row repairer, inferred-schema type checker,
and clean CSV + JSON audit report exporter.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple


ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
INT_RE = re.compile(r"^-?\d+$")
FLOAT_RE = re.compile(r"^-?\d+\.\d+$")


def sniff_delimiter(sample: str) -> str:
    candidates = [",", "\t", ";", "|"]
    lines = [ln for ln in sample.splitlines()[:10] if ln.strip()]
    best, best_score = ",", -1.0
    for d in candidates:
        counts = [ln.count(d) for ln in lines]
        if not counts or max(counts) == 0:
            continue
        avg = sum(counts) / len(counts)
        var = sum((c - avg) ** 2 for c in counts) / len(counts)
        score = avg / (1.0 + var)
        if score > best_score:
            best, best_score = d, score
    return best


def infer_type(val: str) -> str:
    v = val.strip()
    if not v:
        return "null"
    if ISO_DATE_RE.match(v):
        return "date"
    if INT_RE.match(v):
        return "int"
    if FLOAT_RE.match(v):
        return "float"
    if v.lower() in ("true", "false"):
        return "bool"
    return "string"


def lint_and_repair(text: str) -> Tuple[Dict[str, object], str]:
    delim = sniff_delimiter(text)
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    if not rows:
        return {"delimiter": delim, "rows": 0, "issues": ["Empty input"]}, ""

    header = [h.strip() for h in rows[0]]
    n_cols = len(header)
    repaired_rows = [header]
    ragged_rows = []
    col_types: List[Dict[str, int]] = [{} for _ in range(n_cols)]

    for r_idx, row in enumerate(rows[1:], start=2):
        if len(row) != n_cols:
            ragged_rows.append({"line": r_idx, "found_cols": len(row), "expected_cols": n_cols})
            if len(row) < n_cols:
                row = row + [""] * (n_cols - len(row))
            else:
                row = row[: n_cols - 1] + [delim.join(row[n_cols - 1 :])]
        repaired_rows.append(row)
        for c_idx, val in enumerate(row):
            t = infer_type(val)
            col_types[c_idx][t] = col_types[c_idx].get(t, 0) + 1

    schema = []
    type_mismatches = []
    for c_idx, h in enumerate(header):
        counts = col_types[c_idx]
        non_null = {k: v for k, v in counts.items() if k != "null"}
        dominant = max(non_null, key=non_null.get) if non_null else "null"
        nulls = counts.get("null", 0)
        total = max(1, len(repaired_rows) - 1)
        anomalies = sum(v for k, v in non_null.items() if k != dominant)
        if anomalies > 0:
            type_mismatches.append({"column": h, "dominant": dominant, "anomalous_cells": anomalies})
        schema.append({"column": h, "inferred_type": dominant, "null_rate": round(nulls / total, 4), "type_counts": counts})

    out_buf = io.StringIO()
    writer = csv.writer(out_buf, lineterminator="\n")
    writer.writerows(repaired_rows)
    report = {
        "delimiter": delim,
        "columns": n_cols,
        "data_rows": len(repaired_rows) - 1,
        "ragged_rows_repaired": len(ragged_rows),
        "ragged_details": ragged_rows,
        "type_mismatches": type_mismatches,
        "schema": schema,
    }
    return report, out_buf.getvalue()


def main() -> None:
    ap = argparse.ArgumentParser(description="CSVLint & Repair CLI")
    ap.add_argument("input_csv", help="Path to CSV/TSV file")
    ap.add_argument("--out-csv", help="Optional path to write repaired CSV")
    args = ap.parse_args()
    rep, clean_csv = lint_and_repair(Path(args.input_csv).read_text(encoding="utf-8"))
    if args.out_csv:
        Path(args.out_csv).write_text(clean_csv, encoding="utf-8")
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
