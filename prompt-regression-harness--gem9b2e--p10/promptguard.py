#!/usr/bin/env python3
"""Prompt Regression Harness (Batch 2 P10 - Real-Demand C-Class Tool)
Deterministic offline evaluator for LLM prompt/output suites: validates JSON-schema
contracts (strict bool/NaN guards), regex assertions, Unicode/CJK-aware token-F1
regression vs baseline, and generates a standalone HTML scorecard report.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List


# Matches ASCII/Unicode word runs OR individual CJK Unified Ideographs
TOKEN_RE = re.compile(r"[\u4e00-\u9fff]|[a-z0-9_]+", re.UNICODE)
SUPPORTED_TYPES = {"str", "int", "float", "bool", "list", "dict"}


def _reject_nan_inf(constant: str):
    raise ValueError(f"Non-standard JSON constant not allowed: {constant}")


def token_f1(pred: str, ref: str) -> float:
    p_toks = TOKEN_RE.findall(pred.lower())
    r_toks = TOKEN_RE.findall(ref.lower())
    if not p_toks and not r_toks:
        return 1.0 if pred.strip() == ref.strip() else 0.0
    if not p_toks or not r_toks:
        return 0.0
    p = Counter(p_toks)
    r = Counter(r_toks)
    overlap = sum((p & r).values())
    if overlap == 0:
        return 0.0
    prec = overlap / sum(p.values())
    rec = overlap / sum(r.values())
    return round(2 * prec * rec / (prec + rec), 4)


def validate_json_contract(output_text: str, schema: Dict[str, Any]) -> List[str]:
    errs: List[str] = []
    try:
        data = json.loads(output_text, parse_constant=_reject_nan_inf)
    except Exception as e:
        return [f"Invalid JSON: {e}"]
    if not isinstance(data, dict):
        return [f"Expected JSON object, got {type(data).__name__}"]
    for req in schema.get("required", []):
        if req not in data:
            errs.append(f"Missing required key '{req}'")
    for k, expected in schema.get("types", {}).items():
        if expected not in SUPPORTED_TYPES:
            errs.append(f"Unsupported schema type '{expected}' for key '{k}'")
            continue
        if k in data:
            v = data[k]
            ok = (
                (expected == "str" and isinstance(v, str))
                or (expected == "int" and isinstance(v, int) and not isinstance(v, bool))
                or (expected == "float" and isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v))
                or (expected == "bool" and isinstance(v, bool))
                or (expected == "list" and isinstance(v, list))
                or (expected == "dict" and isinstance(v, dict))
            )
            if not ok:
                errs.append(f"Key '{k}' expected {expected}, got {type(v).__name__}")
    return errs


def evaluate_suite(cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not isinstance(cases, list):
        raise ValueError("Suite cases must be a JSON list of case objects")
    results = []
    passed = 0
    for c in cases:
        if not isinstance(c, dict):
            raise ValueError("Each suite case must be a JSON object")
        cid = str(c.get("id", "unnamed"))
        out = str(c.get("candidate_output", ""))
        base = c.get("baseline_output")
        failures: List[str] = []
        if "json_schema" in c and c["json_schema"]:
            failures.extend(validate_json_contract(out, c["json_schema"]))
        for pat in c.get("must_match", []):
            try:
                if not re.search(pat, out, re.I):
                    failures.append(f"Regex mismatch: /{pat}/")
            except re.error as e:
                failures.append(f"Invalid regex '/{pat}/': {e}")
        for bad in c.get("must_not_contain", []):
            if bad.lower() in out.lower():
                failures.append(f"Forbidden substring found: '{bad}'")
        f1 = token_f1(out, str(base)) if base is not None else None
        min_f1 = float(c.get("min_token_f1", 0.0))
        if f1 is not None and f1 < min_f1:
            failures.append(f"Token-F1 {f1} < threshold {min_f1}")
        ok = len(failures) == 0
        if ok:
            passed += 1
        results.append({"id": cid, "passed": ok, "token_f1": f1, "failures": failures})
    return {
        "total": len(cases),
        "passed": passed,
        "failed": len(cases) - passed,
        "pass_rate": round(passed / max(1, len(cases)), 4),
        "cases": results,
    }


def render_html(report: Dict[str, Any]) -> str:
    rows = []
    for c in report["cases"]:
        badge = "<span style='color:#10b981;font-weight:700'>PASS</span>" if c["passed"] else "<span style='color:#ef4444;font-weight:700'>FAIL</span>"
        f1 = "-" if c["token_f1"] is None else f"{c['token_f1']:.3f}"
        fail_txt = "; ".join(c["failures"]) if c["failures"] else "All contracts satisfied"
        rows.append(f"<tr><td>{html.escape(c['id'])}</td><td>{badge}</td><td>{f1}</td><td>{html.escape(fail_txt)}</td></tr>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>PromptGuard Scorecard</title>"
        "<style>body{font-family:system-ui;background:#0f172a;color:#e2e8f0;padding:24px}"
        "table{border-collapse:collapse;width:100%;max-width:960px;background:#1e293b;border-radius:8px;overflow:hidden}"
        "th,td{padding:10px 14px;border-bottom:1px solid #334155;text-align:left;font-size:13px}th{background:#020617}</style></head><body>"
        f"<h1>PromptGuard Regression Scorecard</h1><p>Passed: <b>{report['passed']}/{report['total']}</b> ({report['pass_rate']*100:.1f}%)</p>"
        f"<table><thead><tr><th>Case ID</th><th>Status</th><th>Token-F1</th><th>Details</th></tr></thead><tbody>{''.join(rows)}</tbody></table></body></html>"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="PromptGuard deterministic regression harness")
    ap.add_argument("suite_json", help="Path to JSON array of test cases")
    ap.add_argument("--out-html", help="Optional HTML scorecard path")
    args = ap.parse_args()
    cases = json.loads(Path(args.suite_json).read_text(encoding="utf-8"))
    rep = evaluate_suite(cases)
    if args.out_html:
        Path(args.out_html).write_text(render_html(rep), encoding="utf-8")
    print(json.dumps(rep, indent=2))
    raise SystemExit(0 if rep["failed"] == 0 else 1)


if __name__ == "__main__":
    main()
