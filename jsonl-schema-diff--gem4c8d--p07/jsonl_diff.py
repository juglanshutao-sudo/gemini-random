#!/usr/bin/env python3
"""JSONL Schema Diff — Streaming Schema Inference & Breaking-Change Detector (Batch 3 P07 - Category C)
Recursively infers dotted field paths (including nested objects and array element types),
detects removed fields, type drift, and nullability regressions across two JSONL snapshots.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Set


def _type_name(val: Any) -> str:
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "bool"
    if isinstance(val, int):
        return "int"
    if isinstance(val, float):
        return "float"
    if isinstance(val, str):
        return "str"
    if isinstance(val, list):
        if not val:
            return "list<empty>"
        elem_types = sorted({_type_name(e) for e in val})
        return f"list<{'|'.join(elem_types)}>"
    if isinstance(val, dict):
        return "dict"
    return type(val).__name__


def _collect_paths(obj: Dict[str, Any], prefix: str, out: Dict[str, str]) -> None:
    for k, v in obj.items():
        path = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict) and v:
            _collect_paths(v, path, out)
        else:
            out[path] = _type_name(v)


def infer_schema(lines: List[str]) -> Dict[str, Any]:
    field_types: Dict[str, Set[str]] = {}
    present_counts: Dict[str, int] = {}
    records = 0
    bad_lines = 0

    for raw in lines:
        raw = raw.strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            bad_lines += 1
            continue
        if not isinstance(obj, dict):
            bad_lines += 1
            continue
        records += 1
        flat: Dict[str, str] = {}
        _collect_paths(obj, "", flat)
        for path, t in flat.items():
            field_types.setdefault(path, set()).add(t)
            present_counts[path] = present_counts.get(path, 0) + 1

    fields = {}
    for k in sorted(field_types):
        nullable = ("null" in field_types[k]) or (present_counts[k] < records)
        non_null_types = sorted(t for t in field_types[k] if t != "null")
        fields[k] = {"types": non_null_types, "nullable": nullable, "presence": round(present_counts[k] / max(1, records), 4)}
    return {"records": records, "bad_lines": bad_lines, "fields": fields}


def diff_schemas(base_lines: List[str], curr_lines: List[str]) -> Dict[str, Any]:
    b = infer_schema(base_lines)
    c = infer_schema(curr_lines)
    breaking: List[Dict[str, Any]] = []
    non_breaking: List[Dict[str, Any]] = []

    b_fields, c_fields = b["fields"], c["fields"]
    for k, bf in b_fields.items():
        if k not in c_fields:
            breaking.append({"kind": "FIELD_REMOVED", "field": k})
            continue
        cf = c_fields[k]
        if set(bf["types"]) != set(cf["types"]):
            breaking.append({"kind": "TYPE_DRIFT", "field": k, "before": bf["types"], "after": cf["types"]})
        if (not bf["nullable"]) and cf["nullable"]:
            breaking.append({"kind": "NULLABILITY_REGRESSION", "field": k})

    for k in sorted(set(c_fields) - set(b_fields)):
        non_breaking.append({"kind": "FIELD_ADDED", "field": k, "types": c_fields[k]["types"]})

    return {
        "status": "FAIL" if (breaking or c["bad_lines"] > 0) else "PASS",
        "baseline_records": b["records"],
        "baseline_bad_lines": b["bad_lines"],
        "current_records": c["records"],
        "current_bad_lines": c["bad_lines"],
        "breaking_changes": breaking,
        "non_breaking_changes": non_breaking,
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="JSONL Schema Diff")
    parser.add_argument("baseline", help="Baseline .jsonl file")
    parser.add_argument("current", help="Current .jsonl file")
    args = parser.parse_args(argv)
    rep = diff_schemas(
        Path(args.baseline).read_text(encoding="utf-8").splitlines(),
        Path(args.current).read_text(encoding="utf-8").splitlines(),
    )
    print(json.dumps(rep, indent=2))
    return 2 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
