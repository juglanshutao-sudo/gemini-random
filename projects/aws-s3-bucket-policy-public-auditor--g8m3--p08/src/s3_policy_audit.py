"""Offline AWS S3 Bucket Policy & ACL JSON security auditor (condition-aware)."""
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
    if not isinstance(cond, dict):
        return False
    for _, mapping in cond.items():
        if isinstance(mapping, dict):
            for k in mapping:
                if k.lower() in RESTRICTING_COND_KEYS:
                    return True
    return False


def _enforces_tls_deny(stmt: dict) -> bool:
    if stmt.get("Effect") != "Deny":
        return False
    if not _is_wildcard_principal(stmt.get("Principal")):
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
        principal = stmt.get("Principal")
        not_principal = stmt.get("NotPrincipal")
        cond = stmt.get("Condition")

        if _enforces_tls_deny(stmt):
            has_tls_deny = True

        if effect == "Allow" and not_principal is not None:
            findings.append(Finding("S3P001", "CRITICAL", sid, "Allow statement uses NotPrincipal (AWS footgun granting broad unintended access)."))

        if effect == "Allow" and _is_wildcard_principal(principal):
            restricted = _has_restricting_condition(cond)
            if not restricted:
                write_acts = [a for a in actions if a in ("*", "s3:*", "s3:putobject", "s3:deleteobject", "s3:putbucketpolicy", "s3:putbucketacl") or a.startswith("s3:put")]
                if write_acts:
                    findings.append(Finding("S3P002", "CRITICAL", sid, f"Unrestricted public wildcard Principal allowed write/admin actions {write_acts} (checkov#4884)."))
                else:
                    findings.append(Finding("S3P003", "HIGH", sid, f"Unrestricted public wildcard Principal allowed read/list actions {actions} without restricting Condition."))
            else:
                # Condition-restricted wildcard is safe (avoids prowler#4257 false positive)
                pass

        if effect == "Allow" and any(a in ("*", "s3:*") for a in actions):
            findings.append(Finding("S3P004", "HIGH", sid, "Overly broad wildcard action ('s3:*' or '*'); follow least privilege."))

        if effect == "Allow" and any(a in ("s3:putbucketpolicy", "s3:deletebucketpolicy") for a in actions) and _is_wildcard_principal(principal) and not _has_restricting_condition(cond):
            findings.append(Finding("S3P005", "CRITICAL", sid, "Public principal can modify or delete bucket policy."))

    if stmts and not has_tls_deny:
        findings.append(Finding("S3P006", "MEDIUM", "policy", "Missing Deny statement enforcing aws:SecureTransport=false (TLS-only access)."))

    # Optional ACL checks if embedded under "Grants"
    for g in _as_list(policy.get("Grants")):
        if not isinstance(g, dict):
            continue
        uri = str((g.get("Grantee") or {}).get("URI") or "")
        perm = str(g.get("Permission") or "")
        if "AllUsers" in uri or "AuthenticatedUsers" in uri:
            sev = "CRITICAL" if perm in ("WRITE", "WRITE_ACP", "FULL_CONTROL") else "HIGH"
            findings.append(Finding("S3P007", sev, "ACL", f"Public ACL grant '{perm}' to '{uri}'."))

    return {
        "file": filename,
        "statements": len(stmts),
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Offline AWS S3 Bucket Policy & ACL Security Auditor")
    ap.add_argument("policy_json", help="Path to S3 bucket policy JSON")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.policy_json, encoding="utf-8") as f:
        data = json.load(f)
    res = audit_s3_policy(data, filename=args.policy_json)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"S3 Policy Audit: {res['file']} ({res['statements']} statements, {res['finding_count']} findings)")
        for item in res["findings"]:
            print(f"  [{item['severity']:8s}] {item['rule_id']} ({item['statement']}): {item['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
