#!/usr/bin/env python3
"""Offline AWS IAM Policy JSON Least-Privilege & Privilege-Escalation Auditor CLI (V3)."""
from __future__ import annotations

import argparse
import fnmatch
import json
import sys
from pathlib import Path
from typing import Any

ESCALATION_ACTIONS = {
    "iam:passrole",
    "iam:createpolicyversion",
    "iam:setdefaultpolicyversion",
    "iam:attachuserpolicy",
    "iam:attachrolepolicy",
    "iam:attachgrouppolicy",
    "iam:putuserpolicy",
    "iam:putrolepolicy",
    "iam:putgrouppolicy",
    "iam:createaccesskey",
    "iam:createloginprofile",
    "iam:updateloginprofile",
    "iam:addusertogroup",
    "iam:createuser",
    "iam:updateassumerolepolicy",
    "sts:assumerole",
    "sts:assumerolewithsaml",
    "sts:assumerolewithwebidentity",
    "lambda:createfunction",
    "lambda:updatefunctioncode",
    "ec2:runinstances",
}


def _as_list(val: Any) -> list[Any]:
    if val is None:
        return []
    return val if isinstance(val, list) else [val]


def _is_meaningful_condition(cond: Any) -> bool:
    """Reject empty or wildcard-only conditions that provide no real guardrail."""
    if not isinstance(cond, dict) or not cond:
        return False
    for op, mapping in cond.items():
        if not isinstance(mapping, dict) or not mapping:
            continue
        for key, vals in mapping.items():
            # Reject trivial Null/wildcard-only conditions
            if op.lower() == "null":
                continue
            vlist = _as_list(vals)
            if any(str(v).strip() not in ("", "*") for v in vlist):
                return True
    return False


def _is_wildcard_resource(res: str) -> bool:
    s = str(res).strip()
    if s == "*":
        return True
    # Partial broad wildcards e.g. arn:aws:s3:::*, arn:aws:iam::*:role/*, arn:aws:*:*:*:*
    if "*" in s and (s.endswith(":*") or s.endswith("/*") or "::*:" in s or ":*:" in s):
        return True
    return False


def _matches_escalation(action_low: str) -> list[str]:
    if action_low in ESCALATION_ACTIONS:
        return [action_low]
    if "*" in action_low or "?" in action_low:
        return [e for e in sorted(ESCALATION_ACTIONS) if fnmatch.fnmatch(e, action_low)]
    return []


def audit_policy(policy: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    if not isinstance(policy, dict) or "Statement" not in policy:
        return [{"rule": "IAM000", "severity": "HIGH", "sid": "-", "msg": "Missing top-level Statement field."}]

    ver = policy.get("Version")
    if ver != "2012-10-17":
        findings.append({
            "rule": "IAM008",
            "severity": "LOW",
            "sid": "-",
            "msg": f"Policy Version is '{ver}' (recommend '2012-10-17').",
        })

    stmts = _as_list(policy.get("Statement"))
    for idx, st in enumerate(stmts):
        if not isinstance(st, dict):
            findings.append({"rule": "IAM000", "severity": "MEDIUM", "sid": f"Statement[{idx}]", "msg": "Non-object entry in Statement array."})
            continue
        sid = str(st.get("Sid") or f"Statement[{idx}]")
        effect = st.get("Effect", "")
        if effect not in ("Allow", "Deny"):
            findings.append({"rule": "IAM000", "severity": "MEDIUM", "sid": sid, "msg": f"Invalid Effect '{effect}' (must be 'Allow' or 'Deny')."})
            continue
        if effect != "Allow":
            continue

        actions = [str(a).lower() for a in _as_list(st.get("Action"))]
        not_actions = _as_list(st.get("NotAction"))
        resources = [str(r) for r in _as_list(st.get("Resource"))]
        not_resources = _as_list(st.get("NotResource"))
        has_cond = _is_meaningful_condition(st.get("Condition"))
        broad_res = any(_is_wildcard_resource(r) for r in resources)

        # IAM001: Full admin wildcard
        if any(a in ("*", "*:*") for a in actions):
            sev = "CRITICAL" if broad_res else "HIGH"
            findings.append({"rule": "IAM001", "severity": sev, "sid": sid, "msg": "Allow with wildcard Action '*' grants unrestricted admin permissions."})

        # IAM002: Service-wide or partial wildcard actions (e.g. iam:*, s3:Get*, *Role)
        svc_wilds = [a for a in actions if ("*" in a or "?" in a) and a not in ("*", "*:*")]
        if svc_wilds:
            findings.append({"rule": "IAM002", "severity": "HIGH", "sid": sid, "msg": f"Wildcard Action(s) {svc_wilds[:4]} violate least privilege."})

        # IAM003: Wildcard Resource (exact '*' or broad ARN wildcard)
        wild_res = [r for r in resources if _is_wildcard_resource(r)]
        if wild_res and not any(a in ("*", "*:*") for a in actions):
            findings.append({"rule": "IAM003", "severity": "MEDIUM", "sid": sid, "msg": f"Broad wildcard Resource {wild_res[:3]} in Allow statement."})

        # IAM004/005: NotAction / NotResource in Allow
        if not_actions:
            findings.append({"rule": "IAM004", "severity": "HIGH", "sid": sid, "msg": "Allow with NotAction implicitly permits all unlisted actions."})
        if not_resources:
            findings.append({"rule": "IAM005", "severity": "HIGH", "sid": sid, "msg": "Allow with NotResource implicitly permits all unlisted resources."})

        # IAM006: Privilege escalation actions (exact or glob-matched)
        esc_hits: set[str] = set()
        for a in actions:
            if a in ("*", "*:*"):
                continue
            esc_hits.update(_matches_escalation(a))
        if esc_hits and (broad_res or not has_cond):
            findings.append({
                "rule": "IAM006",
                "severity": "CRITICAL",
                "sid": sid,
                "msg": f"Unconstrained privilege-escalation action(s) {sorted(esc_hits)[:5]} without scoped Resource + meaningful Condition.",
            })

        # IAM007: Public Principal or NotPrincipal in Allow
        principal = st.get("Principal")
        not_principal = st.get("NotPrincipal")
        if not_principal is not None:
            findings.append({"rule": "IAM007", "severity": "CRITICAL", "sid": sid, "msg": "Allow with NotPrincipal grants access to all principals except the excluded ones."})
        elif principal is not None:
            is_pub = principal == "*"
            if isinstance(principal, dict):
                for vals in principal.values():
                    for p in _as_list(vals):
                        ps = str(p).strip()
                        if ps == "*" or ":*:" in ps or ps.endswith(":*"):
                            is_pub = True
            if is_pub and not has_cond:
                findings.append({"rule": "IAM007", "severity": "CRITICAL", "sid": sid, "msg": "Public/wildcard Principal without meaningful Condition."})

    return findings


def self_test() -> int:
    bad = {
        "Version": "2012-10-17",
        "Statement": [
            {"Sid": "Admin", "Effect": "Allow", "Action": "*", "Resource": "*"},
            {"Sid": "EscGlob", "Effect": "Allow", "Action": "iam:Pass*", "Resource": "arn:aws:iam::*:role/*", "Condition": {"StringEquals": {"aws:PrincipalOrgID": "*"}}},
            {"Sid": "NotPrin", "Effect": "Allow", "NotPrincipal": {"AWS": "arn:aws:iam::123456789012:root"}, "Action": "s3:GetObject", "Resource": "arn:aws:s3:::demo/*"},
        ],
    }
    good = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "ScopedRead",
                "Effect": "Allow",
                "Action": ["s3:GetObject"],
                "Resource": ["arn:aws:s3:::my-bucket/prefix/report.json"],
                "Condition": {"StringEquals": {"aws:PrincipalOrgID": "o-1234567890"}},
            }
        ],
    }
    f_bad = {f["rule"] for f in audit_policy(bad)}
    f_good = audit_policy(good)
    assert {"IAM001", "IAM002", "IAM003", "IAM006", "IAM007"}.issubset(f_bad), f"Expected critical rules, got {f_bad}"
    assert len(f_good) == 0, f"Expected 0 findings on scoped policy, got {f_good}"
    print("iam_audit self-test: 2/2 PASS (including glob/condition/NotPrincipal bypass checks)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline AWS IAM Policy JSON Security Auditor")
    ap.add_argument("policy_file", nargs="?", help="Path to IAM policy JSON file")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in tests")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.policy_file:
        ap.print_help()
        return 2
    try:
        data = json.loads(Path(args.policy_file).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: failed to read/parse policy file: {exc}", file=sys.stderr)
        return 2
    findings = audit_policy(data)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['sid']}): {f['msg']}")
        if not findings:
            print("OK: 0 findings.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
