"""Offline AWS S3 Bucket Policy & ACL JSON security auditor (V2: operator-aware Condition + NotAction)."""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass


@dataclass
class Finding:
    rule_id: str
    severity: str
    statement: str
    message: str


RESTRICTING_COND_KEYS = {
    "aws:principalorgid", "aws:sourceaccount", "aws:sourcearn",
    "aws:sourcevpc", "aws:sourcevpce", "aws:sourceip", "aws:principalarn",
    "s3:dataaccesspointaccount",
}
POSITIVE_OPS = {
    "stringequals", "stringequalsignorecase", "arnequals", "arnlike",
    "ipaddress", "foranyvalue:stringequals", "forallvalues:stringequals",
}


def _as_list(val) -> list:
    if val is None:
        return []
    return val if isinstance(val, list) else [val]


def _is_wildcard_principal(principal) -> bool:
    if principal == "*":
        return True
    if isinstance(principal, dict):
        for v in principal.values():
            if "*" in _as_list(v):
                return True
    return False


def _has_restricting_condition(cond) -> bool:
    """Only accept positive equality/CIDR operators with non-universal values (fixes StringNotEquals bypass)."""
    if not isinstance(cond, dict):
        return False
    for op, mapping in cond.items():
        if op.lower() not in POSITIVE_OPS or not isinstance(mapping, dict):
            continue
        for k, v in mapping.items():
            if k.lower() not in RESTRICTING_COND_KEYS:
                continue
            vals = [str(x).strip() for x in _as_list(v)]
            if vals and all(x not in ("", "*", "0.0.0.0/0", "::/0") for x in vals):
                return True
    return False


def _enforces_tls_deny(stmt: dict) -> bool:
    if stmt.get("Effect") != "Deny":
        return False
    if not _is_wildcard_principal(stmt.get("Principal")):
        return False
    if stmt.get("NotAction") is not None:
        return False
    actions = [str(a).lower() for a in _as_list(stmt.get("Action"))]
    if not any(a in ("*", "s3:*") for a in actions):
        return False
    resources = [str(r) for r in _as_list(stmt.get("Resource"))]
    if not any(r == "*" or r.endswith("/*") for r in resources):
        return False
    cond = stmt.get("Condition") or {}
    if not isinstance(cond, dict):
        return False
    for op, mapping in cond.items():
        if op.lower() == "bool" and isinstance(mapping, dict):
            for k, v in mapping.items():
                if k.lower() == "aws:securetransport" and str(v).lower() == "false":
                    return True
    return False


def audit_s3_policy(policy: dict, filename: str = "bucket-policy.json") -> dict:
    findings: list[Finding] = []
    if not isinstance(policy, dict):
        findings.append(Finding("S3P000", "CRITICAL", "root", "Policy document must be a JSON object."))
        return {"file": filename, "statements": 0, "finding_count": 1, "findings": [asdict(f) for f in findings]}

    stmts = _as_list(policy.get("Statement"))
    has_tls_deny = False

    for idx, stmt in enumerate(stmts):
        if not isinstance(stmt, dict):
            continue
        sid = str(stmt.get("Sid") or f"Statement[{idx}]")
        effect = stmt.get("Effect", "")
        actions = [str(a).lower() for a in _as_list(stmt.get("Action"))]
        has_not_action = stmt.get("NotAction") is not None
        principal = stmt.get("Principal")
        not_principal = stmt.get("NotPrincipal")
        cond = stmt.get("Condition")

        if _enforces_tls_deny(stmt):
            has_tls_deny = True

        if effect == "Allow" and not_principal is not None:
            findings.append(Finding("S3P001", "CRITICAL", sid, "Allow statement uses NotPrincipal."))

        is_pub_unrestricted = effect == "Allow" and _is_wildcard_principal(principal) and not _has_restricting_condition(cond)
        if effect == "Allow" and has_not_action:
            sev = "CRITICAL" if is_pub_unrestricted else "HIGH"
            findings.append(Finding("S3P004", sev, sid, "Allow statement uses NotAction (grants all other S3 actions implicitly)."))
            if is_pub_unrestricted:
                findings.append(Finding("S3P002", "CRITICAL", sid, "Unrestricted public wildcard Principal combined with NotAction grants write/admin access."))

        if is_pub_unrestricted and actions:
            write_acts = [a for a in actions if a in ("*", "s3:*") or a.startswith("s3:put") or a.startswith("s3:delete") or a in ("s3:abortmultipartupload", "s3:restoreobject")]
            if write_acts:
                findings.append(Finding("S3P002", "CRITICAL", sid, f"Unrestricted public wildcard Principal allowed write/admin actions {write_acts}."))
            else:
                findings.append(Finding("S3P003", "HIGH", sid, f"Unrestricted public wildcard Principal allowed read/list actions {actions}."))

        if effect == "Allow" and any(a in ("*", "s3:*") for a in actions):
            findings.append(Finding("S3P004", "HIGH", sid, "Overly broad wildcard action ('s3:*' or '*')."))

    if stmts and not has_tls_deny:
        findings.append(Finding("S3P006", "MEDIUM", "policy", "Missing bucket-wide Deny statement enforcing aws:SecureTransport=false."))

    for g in _as_list(policy.get("Grants")):
        if not isinstance(g, dict):
            continue
        grantee = g.get("Grantee")
        if not isinstance(grantee, dict):
            continue
        uri = str(grantee.get("URI") or "")
        perm = str(g.get("Permission") or "")
        if "AllUsers" in uri or "AuthenticatedUsers" in uri:
            sev = "CRITICAL" if perm in ("WRITE", "WRITE_ACP", "FULL_CONTROL") else "HIGH"
            findings.append(Finding("S3P007", sev, "ACL", f"Public ACL grant '{perm}' to '{uri}'."))

    return {"file": filename, "statements": len(stmts), "finding_count": len(findings), "findings": [asdict(f) for f in findings]}
