#!/usr/bin/env python3
"""
P14: prompt-eval-diff-harness — Offline LLM prompt-regression & A/B evaluation harness.
Separates hard gates (JSON keys/types, regex, numeric tolerance, citation grounding) from graded
scores (ROUGE-L, token-F1), computes exact two-sided binomial McNemar p-value on discordant pairs (b, c),
and surfaces newly broken regression cases first.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def token_f1(pred: str, ref: str) -> float:
    pt = tokenize(pred)
    rt = tokenize(ref)
    if not pt and not rt:
        return 1.0
    if not pt or not rt:
        return 0.0
    pc: Dict[str, int] = {}
    for t in pt:
        pc[t] = pc.get(t, 0) + 1
    overlap = 0
    for t in rt:
        if pc.get(t, 0) > 0:
            overlap += 1
            pc[t] -= 1
    if overlap == 0:
        return 0.0
    prec = overlap / len(pt)
    rec = overlap / len(rt)
    return 2.0 * prec * rec / (prec + rec)


def rouge_l(pred: str, ref: str) -> float:
    a, b = tokenize(pred), tokenize(ref)
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    m, n = len(a), len(b)
    dp = [0] * (n + 1)
    for i in range(1, m + 1):
        prev = 0
        for j in range(1, n + 1):
            tmp = dp[j]
            if a[i - 1] == b[j - 1]:
                dp[j] = prev + 1
            else:
                dp[j] = max(dp[j], dp[j - 1])
            prev = tmp
    lcs = dp[n]
    if lcs == 0:
        return 0.0
    prec = lcs / m
    rec = lcs / n
    return 2.0 * prec * rec / (prec + rec)


def exact_mcnemar_pvalue(b: int, c: int) -> float:
    """Exact two-sided binomial McNemar test on discordant pairs (b = A fail/B pass, c = A pass/B fail)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return min(1.0, 2.0 * tail)


def evaluate_assertions(output: str, assertions: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
    failures: List[str] = []
    for a in assertions:
        kind = a.get("type")
        if kind == "json_keys":
            try:
                cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", output.strip(), flags=re.IGNORECASE)
                obj = json.loads(cleaned)
                if not isinstance(obj, dict):
                    failures.append("json_keys: output is not a JSON object")
                else:
                    missing = [k for k in a.get("keys", []) if k not in obj]
                    if missing:
                        failures.append(f"json_keys: missing {missing}")
            except json.JSONDecodeError as e:
                failures.append(f"json_keys: invalid JSON ({e.msg})")
        elif kind == "regex":
            pat = a["pattern"]
            if not re.search(pat, output):
                failures.append(f"regex: pattern '{pat}' not matched")
        elif kind == "numeric_tol":
            nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", output)]
            target = float(a["expected"])
            tol = float(a.get("tol", 1e-3))
            if not any(abs(v - target) <= tol for v in nums):
                failures.append(f"numeric_tol: expected {target}±{tol} not found")
        elif kind == "citations_grounded":
            allowed = set(a.get("valid_ids", []))
            cited = set(re.findall(r"\[([A-Za-z0-9._-]+)\]", output))
            if not cited:
                failures.append("citations_grounded: no citations found")
            hallucinated = sorted(cited - allowed)
            if hallucinated:
                failures.append(f"citations_grounded: hallucinated IDs {hallucinated}")
    return (len(failures) == 0), failures


def compare_runs(cases: List[Dict[str, Any]], outputs_a: Dict[str, str], outputs_b: Dict[str, str]) -> Dict[str, Any]:
    rows = []
    b_improved = 0  # A fail, B pass
    c_regressed = 0  # A pass, B fail
    pass_a = 0
    pass_b = 0
    f1_a_list, f1_b_list = [], []
    rl_a_list, rl_b_list = [], []

    for case in cases:
        cid = case["id"]
        ref = case.get("reference", "")
        assertions = case.get("assertions", [])
        out_a = outputs_a.get(cid, "")
        out_b = outputs_b.get(cid, "")

        ok_a, fail_a = evaluate_assertions(out_a, assertions)
        ok_b, fail_b = evaluate_assertions(out_b, assertions)
        pass_a += int(ok_a)
        pass_b += int(ok_b)

        if (not ok_a) and ok_b:
            delta_status = "IMPROVED"
            b_improved += 1
        elif ok_a and (not ok_b):
            delta_status = "REGRESSED"
            c_regressed += 1
        elif ok_a and ok_b:
            delta_status = "BOTH_PASS"
        else:
            delta_status = "BOTH_FAIL"

        f1_a = token_f1(out_a, ref) if ref else 1.0
        f1_b = token_f1(out_b, ref) if ref else 1.0
        rl_a = rouge_l(out_a, ref) if ref else 1.0
        rl_b = rouge_l(out_b, ref) if ref else 1.0
        f1_a_list.append(f1_a)
        f1_b_list.append(f1_b)
        rl_a_list.append(rl_a)
        rl_b_list.append(rl_b)

        rows.append({
            "case_id": cid,
            "status": delta_status,
            "pass_a": ok_a,
            "pass_b": ok_b,
            "failures_a": fail_a,
            "failures_b": fail_b,
            "token_f1_a": round(f1_a, 4),
            "token_f1_b": round(f1_b, 4),
            "rouge_l_a": round(rl_a, 4),
            "rouge_l_b": round(rl_b, 4),
        })

    # Surface regressions first, then both_fail, then improved, then both_pass
    priority = {"REGRESSED": 0, "BOTH_FAIL": 1, "IMPROVED": 2, "BOTH_PASS": 3}
    rows.sort(key=lambda r: (priority[r["status"]], r["case_id"]))

    n = max(1, len(cases))
    pval = exact_mcnemar_pvalue(b_improved, c_regressed)
    return {
        "n_cases": len(cases),
        "pass_rate_a": round(pass_a / n, 4),
        "pass_rate_b": round(pass_b / n, 4),
        "discordant_b_improved": b_improved,
        "discordant_c_regressed": c_regressed,
        "mcnemar_exact_p": round(pval, 6),
        "significant_0_05": pval < 0.05,
        "mean_token_f1_a": round(sum(f1_a_list) / n, 4),
        "mean_token_f1_b": round(sum(f1_b_list) / n, 4),
        "mean_rouge_l_a": round(sum(rl_a_list) / n, 4),
        "mean_rouge_l_b": round(sum(rl_b_list) / n, 4),
        "regression_gate_passed": (len(cases) > 0 and c_regressed == 0),
        "cases": rows,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Offline LLM prompt-regression & A/B diff harness")
    parser.add_argument("suite_json", type=Path)
    parser.add_argument("run_a_json", type=Path)
    parser.add_argument("run_b_json", type=Path)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    cases = json.loads(args.suite_json.read_text(encoding="utf-8"))
    out_a = json.loads(args.run_a_json.read_text(encoding="utf-8"))
    out_b = json.loads(args.run_b_json.read_text(encoding="utf-8"))
    rep = compare_runs(cases, out_a, out_b)

    if args.format == "json":
        print(json.dumps(rep, indent=2))
    else:
        print(
            f"Prompt A/B Diff (n={rep['n_cases']}): "
            f"Pass A={rep['pass_rate_a']:.1%} -> B={rep['pass_rate_b']:.1%} | "
            f"Discordant (+{rep['discordant_b_improved']}/-{rep['discordant_c_regressed']}) | "
            f"Exact McNemar p={rep['mcnemar_exact_p']:.5f}"
        )
        for r in rep["cases"]:
            if r["status"] in ("REGRESSED", "IMPROVED", "BOTH_FAIL"):
                print(f"  [{r['status']:<9}] {r['case_id']}: F1 {r['token_f1_a']:.2f}->{r['token_f1_b']:.2f} | B fails={r['failures_b']}")
    return 0 if rep["regression_gate_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
