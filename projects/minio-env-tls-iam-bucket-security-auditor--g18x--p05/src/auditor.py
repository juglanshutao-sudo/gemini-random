"""Offline MinIO Server Environment & Config Security Auditor (V2 Red-Team Hardened)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

RULE_CATALOG = {
    "MINIO-CRED-001": "Default or weak MINIO_ROOT_USER / MINIO_ROOT_PASSWORD configured.",
    "MINIO-CRED-002": "Deprecated MINIO_ACCESS_KEY / MINIO_SECRET_KEY environment variables used.",
    "MINIO-TLS-001": "MinIO API or Console uses plaintext http:// or lacks non-empty TLS cert directory.",
    "MINIO-NET-001": "MinIO Console exposed on wildcard interface.",
    "MINIO-KMS-001": "Hardcoded plaintext/fallback MINIO_KMS_SECRET_KEY or MINIO_KMS_AUTO_ENCRYPTION=off.",
    "MINIO-IAM-001": "Overly permissive wildcard IAM/bucket policy (Principal: * / AWS:[*] or Action: s3:*).",
}

WEAK_USERS = {"minioadmin", "admin", "root", "minio", "test"}
WEAK_PASSWORDS = {"minioadmin", "password", "admin", "12345678", "secret", "changeme", "root"}


def _strip_inline_comment(val: str) -> str:
    in_q = None
    out = []
    for i, ch in enumerate(val):
        if ch in ('"', "'"):
            if in_q is None:
                in_q = ch
            elif in_q == ch:
                in_q = None
            out.append(ch)
        elif ch == "#" and in_q is None and (i == 0 or val[i - 1].isspace()):
            break
        else:
            out.append(ch)
    return "".join(out).strip().strip('"').strip("'")


def _is_env_ref_only(val: str) -> bool:
    return bool(re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}", val.strip()))


def _parse_env(text: str) -> Dict[str, tuple[int, str]]:
    kv: Dict[str, tuple[int, str]] = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        kv[k.strip()] = (idx, _strip_inline_comment(v))
    return kv


def audit_minio_env(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    kv = _parse_env(text)

    if "MINIO_ROOT_USER" in kv:
        ln, u = kv["MINIO_ROOT_USER"]
        if u.lower() in WEAK_USERS or len(u) < 4:
            findings.append({"rule_id": "MINIO-CRED-001", "severity": "CRITICAL", "line": ln,
                             "message": f"Weak or default MINIO_ROOT_USER '{u}'."})
    if "MINIO_ROOT_PASSWORD" in kv:
        ln, p = kv["MINIO_ROOT_PASSWORD"]
        if p.lower() in WEAK_PASSWORDS or len(p) < 12:
            findings.append({"rule_id": "MINIO-CRED-001", "severity": "CRITICAL", "line": ln,
                             "message": "Weak/default/short MINIO_ROOT_PASSWORD (<12 chars)."})

    for dep in ("MINIO_ACCESS_KEY", "MINIO_SECRET_KEY"):
        if dep in kv:
            findings.append({"rule_id": "MINIO-CRED-002", "severity": "HIGH", "line": kv[dep][0],
                             "message": f"Deprecated {dep} used; migrate to MINIO_ROOT_* and service accounts."})

    opts_ln, opts = kv.get("MINIO_OPTS", (1, ""))
    certs_val = kv.get("MINIO_CERTS_DIR", (1, ""))[1].strip()
    has_certs = bool(re.search(r"--certs-dir[\s=]+[\"']?\S+", opts)) or bool(certs_val)
    for k in ("MINIO_SERVER_URL", "MINIO_BROWSER_REDIRECT_URL"):
        if k in kv and kv[k][1].lower().startswith("http://"):
            findings.append({"rule_id": "MINIO-TLS-001", "severity": "HIGH", "line": kv[k][0],
                             "message": f"{k} uses plaintext http:// instead of https://."})
    if not has_certs and not any(f["rule_id"] == "MINIO-TLS-001" for f in findings):
        findings.append({"rule_id": "MINIO-TLS-001", "severity": "HIGH", "line": opts_ln,
                         "message": "No non-empty TLS --certs-dir or MINIO_CERTS_DIR configured."})

    m_con = re.search(r"--console-address[\s=]+[\"']?(\S+?)[\"']?(?:\s|$)", opts)
    if m_con:
        addr = m_con.group(1)
        if addr.startswith(":") or addr.startswith("0.0.0.0:") or addr.startswith("[::]:"):
            findings.append({"rule_id": "MINIO-NET-001", "severity": "MEDIUM", "line": opts_ln,
                             "message": f"MinIO Console bound to wildcard '{addr}'."})

    if "MINIO_KMS_SECRET_KEY" in kv:
        ln, v = kv["MINIO_KMS_SECRET_KEY"]
        if v and not _is_env_ref_only(v):
            findings.append({"rule_id": "MINIO-KMS-001", "severity": "HIGH", "line": ln,
                             "message": "Hardcoded or fallback-default MINIO_KMS_SECRET_KEY embedded in env file."})
    if "MINIO_KMS_AUTO_ENCRYPTION" in kv and kv["MINIO_KMS_AUTO_ENCRYPTION"][1].lower() in ("off", "false", "0"):
        findings.append({"rule_id": "MINIO-KMS-001", "severity": "MEDIUM", "line": kv["MINIO_KMS_AUTO_ENCRYPTION"][0],
                         "message": "MINIO_KMS_AUTO_ENCRYPTION is disabled."})

    if re.search(r'"Principal"\s*:\s*(?:"\*"|\{\s*"AWS"\s*:\s*(?:"\*"|\[\s*"\*"\s*\])\s*\})|"Action"\s*:\s*(?:"s3:\*"|\[\s*"s3:\*"\s*\])', text):
        findings.append({"rule_id": "MINIO-IAM-001", "severity": "CRITICAL", "line": 1,
                         "message": "Overly permissive wildcard IAM/bucket policy detected."})

    return findings

def to_sarif(findings: List[Dict[str, Any]], target: str, tool_name: str = "security-auditor") -> Dict[str, Any]:
    return {
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "rules": [{"id": k, "shortDescription": {"text": v}} for k, v in RULE_CATALOG.items()]}},
            "results": [{"ruleId": f["rule_id"], "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                         "message": {"text": f["message"]},
                         "locations": [{"physicalLocation": {"artifactLocation": {"uri": target}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}]} for f in findings],
        }],
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit MinIO server env/config security.")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    args = ap.parse_args(argv)
    findings = audit_minio_env(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings, str(args.config), "minio-env-security-auditor"), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
