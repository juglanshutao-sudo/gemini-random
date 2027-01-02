#!/usr/bin/env python3
"""Streaming CSV/TSV dialect, BOM, ragged-row, mixed-type & IQR/MAD outlier profiler (V2)."""
from __future__ import annotations
import argparse
import csv
import io
import json
import re
import statistics
from pathlib import Path
from typing import Any, Dict, List

INT_RE = re.compile(r"^[+-]?\d+$")
FLOAT_RE = re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}:\d{2})?$")
PARTIAL_DATE_RE = re.compile(r"^\d{4}-\d{2}$")
NUMERIC_SENTINELS = {"-999", "-9999", "99999"}


def _classify_cell(val: str) -> str:
    s = val.strip()
    if s == "" or s in {"N/A", "NA", "NULL", "null", "None"}:
        return "null"
    if s.lower() in {"true", "false"}:
        return "bool"
    if INT_RE.match(s):
        if len(s) > 1 and s[0] == "0":
            return "leading_zero_id"
        return "int"
    if FLOAT_RE.match(s):
        return "float"
    if ISO_DATE_RE.match(s):
        return "date"
    if PARTIAL_DATE_RE.match(s):
        return "partial_date"
    return "string"


def profile_csv_bytes(raw: bytes, key_col: str | None = None) -> Dict[str, Any]:
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig" if has_bom else "utf-8", errors="replace")
    if not text.strip():
        return {"error": "empty file", "has_utf8_bom": has_bom, "delimiter": ",", "row_count": 0, "columns": []}

    sample = text[:8192]
    lines = sample.splitlines()
    first_line = lines[0] if lines else ""
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = "\t" if "\t" in first_line else ","

    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    headers = next(reader, None)
    if not headers:
        return {"error": "empty file", "has_utf8_bom": has_bom, "delimiter": delimiter, "row_count": 0, "columns": []}

    expected_cols = len(headers)
    ragged_rows = []
    col_types: List[Dict[str, int]] = [{} for _ in headers]
    col_nums: List[List[float]] = [[] for _ in headers]
    col_sentinels: List[int] = [0 for _ in headers]
    seen_keys = set()
    dup_keys = []
    key_idx = headers.index(key_col) if (key_col and key_col in headers) else None
    row_count = 0

    for r_idx, row in enumerate(reader, start=2):
        row_count += 1
        if len(row) != expected_cols:
            ragged_rows.append({"line": r_idx, "expected": expected_cols, "actual": len(row)})
            continue
        if key_idx is not None:
            kv = row[key_idx]
            if kv in seen_keys:
                dup_keys.append({"line": r_idx, "key": kv})
            seen_keys.add(kv)
        for c_idx, cell in enumerate(row):
            s_cell = cell.strip()
            if s_cell in NUMERIC_SENTINELS:
                col_sentinels[c_idx] += 1
                col_types[c_idx]["sentinel"] = col_types[c_idx].get("sentinel", 0) + 1
                continue
            t = _classify_cell(cell)
            col_types[c_idx][t] = col_types[c_idx].get(t, 0) + 1
            if t in ("int", "float"):
                col_nums[c_idx].append(float(s_cell))

    columns = []
    for c_idx, h in enumerate(headers):
        tmap = col_types[c_idx]
        non_null_types = {k: v for k, v in tmap.items() if k not in ("null", "sentinel")}
        mixed = len(non_null_types) > 1 and not set(non_null_types.keys()).issubset({"int", "float"})
        nums = sorted(col_nums[c_idx])
        iqr_outliers = 0
        mad_outliers = 0
        if len(nums) >= 4:
            q1, _, q3 = statistics.quantiles(nums, n=4, method="inclusive")
            iqr = q3 - q1
            lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            iqr_outliers = sum(1 for x in nums if x < lo or x > hi)
            med = statistics.median(nums)
            mad = statistics.median([abs(x - med) for x in nums])
            if mad > 0:
                mad_outliers = sum(1 for x in nums if 0.6745 * abs(x - med) / mad > 3.5)

        columns.append({
            "name": h, "type_counts": tmap, "mixed_type_anomaly": mixed,
            "partial_date_count": tmap.get("partial_date", 0),
            "leading_zero_id_count": tmap.get("leading_zero_id", 0),
            "sentinel_numeric_count": col_sentinels[c_idx],
            "iqr_outliers": iqr_outliers, "mad_outliers": mad_outliers,
        })

    return {
        "has_utf8_bom": has_bom, "delimiter": delimiter,
        "row_count": row_count, "column_count": expected_cols,
        "ragged_rows": ragged_rows, "duplicate_keys": dup_keys, "columns": columns,
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Streaming CSV/TSV schema & anomaly profiler")
    ap.add_argument("file")
    ap.add_argument("--key-col", default=None)
    ap.add_argument("--format", choices=["json", "markdown"], default="json")
    args = ap.parse_args(argv)
    rep = profile_csv_bytes(Path(args.file).read_bytes(), key_col=args.key_col)
    if args.format == "json":
        print(json.dumps(rep, indent=2))
    else:
        print(f"# CSV Profile: {args.file}\n- BOM: {rep['has_utf8_bom']} | Delimiter: `{rep['delimiter']}` | Rows: {rep['row_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
