#!/usr/bin/env python3
"""Streaming CSV/TSV dialect, BOM, ragged-row, mixed-type & IQR/MAD outlier profiler."""
from __future__ import annotations
import argparse
import csv
import io
import json
import math
import re
import statistics
from pathlib import Path
from typing import Any, Dict, List

INT_RE = re.compile(r"^[+-]?\d+$")
FLOAT_RE = re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}:\d{2})?$")
PARTIAL_DATE_RE = re.compile(r"^\d{4}-\d{2}$")
SENTINELS = {"-999", "-9999", "99999", "N/A", "NA", "NULL", "null", "None", ""}


def _classify_cell(val: str) -> str:
    s = val.strip()
    if s == "" or s in {"N/A", "NA", "NULL", "null", "None"}:
        return "null"
    if s.lower() in {"true", "false"}:
        return "bool"
    if INT_RE.match(s):
        # Preserve leading-zero IDs (e.g. "00123") as string-id warning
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
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = "\t" if "\t" in sample.splitlines()[0] else ","

    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = list(reader)
    if not rows:
        return {"error": "empty file", "has_bom": has_bom, "delimiter": delimiter}

    headers = rows[0]
    expected_cols = len(headers)
    ragged_rows = []
    col_types: List[Dict[str, int]] = [{} for _ in headers]
    col_nums: List[List[float]] = [[] for _ in headers]
    col_sentinels: List[int] = [0 for _ in headers]
    seen_keys = set()
    dup_keys = []
    key_idx = headers.index(key_col) if (key_col and key_col in headers) else None

    for r_idx, row in enumerate(rows[1:], start=2):
        if len(row) != expected_cols:
            ragged_rows.append({"line": r_idx, "expected": expected_cols, "actual": len(row)})
            continue
        if key_idx is not None:
            kv = row[key_idx]
            if kv in seen_keys:
                dup_keys.append({"line": r_idx, "key": kv})
            seen_keys.add(kv)
        for c_idx, cell in enumerate(row):
            if cell.strip() in {"-999", "-9999", "99999"}:
                col_sentinels[c_idx] += 1
            t = _classify_cell(cell)
            col_types[c_idx][t] = col_types[c_idx].get(t, 0) + 1
            if t in ("int", "float"):
                col_nums[c_idx].append(float(cell.strip()))

    columns = []
    for c_idx, h in enumerate(headers):
        tmap = col_types[c_idx]
        non_null_types = {k: v for k, v in tmap.items() if k != "null"}
        mixed = len(non_null_types) > 1 and not set(non_null_types.keys()).issubset({"int", "float"})
        nums = sorted(col_nums[c_idx])
        iqr_outliers = 0
        mad_outliers = 0
        if len(nums) >= 4:
            q1 = nums[len(nums) // 4]
            q3 = nums[(3 * len(nums)) // 4]
            iqr = q3 - q1
            lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            iqr_outliers = sum(1 for x in nums if x < lo or x > hi)
            med = statistics.median(nums)
            mad = statistics.median([abs(x - med) for x in nums])
            if mad > 0:
                mad_outliers = sum(1 for x in nums if 0.6745 * abs(x - med) / mad > 3.5)

        columns.append({
            "name": h,
            "type_counts": tmap,
            "mixed_type_anomaly": mixed,
            "partial_date_count": tmap.get("partial_date", 0),
            "leading_zero_id_count": tmap.get("leading_zero_id", 0),
            "sentinel_numeric_count": col_sentinels[c_idx],
            "iqr_outliers": iqr_outliers,
            "mad_outliers": mad_outliers,
        })

    return {
        "has_utf8_bom": has_bom,
        "delimiter": delimiter,
        "row_count": len(rows) - 1,
        "column_count": expected_cols,
        "ragged_rows": ragged_rows,
        "duplicate_keys": dup_keys,
        "columns": columns,
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Streaming CSV/TSV schema & anomaly profiler")
    ap.add_argument("file", help="Path to CSV/TSV file")
    ap.add_argument("--key-col", default=None)
    ap.add_argument("--format", choices=["json", "markdown"], default="json")
    args = ap.parse_args(argv)

    rep = profile_csv_bytes(Path(args.file).read_bytes(), key_col=args.key_col)
    if args.format == "json":
        print(json.dumps(rep, indent=2))
    else:
        print(f"# CSV Profile: {args.file}\n- BOM: {rep['has_utf8_bom']} | Delimiter: `{rep['delimiter']}` | Rows: {rep['row_count']} | Ragged: {len(rep['ragged_rows'])}")
        for c in rep["columns"]:
            print(f"- **{c['name']}**: types={c['type_counts']} mixed={c['mixed_type_anomaly']} iqr_out={c['iqr_outliers']} mad_out={c['mad_outliers']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
