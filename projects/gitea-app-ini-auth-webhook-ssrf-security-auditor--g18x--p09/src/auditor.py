"""Offline Gitea app.ini Security Auditor (V2 Red-Team Hardened)."""
from __future__ import annotations

import argparse
import configparser
import ipaddress
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

RULE_CATALOG = {
    "GITEA-SEC-001": "Missing/weak SECRET_KEY or INSTALL_LOCK != true in [security].",
    "GITEA-TLS-001": "Plaintext HTTP protocol or COOKIE_SECURE != true.",
    "GITEA-REG-001": "Open self-registration enabled (DISABLE_REGISTRATION = false).",
    "GITEA-SSRF-001": "Webhook ALLOWED_HOST_LIST/ALLOW_LOCALNETWORKS permits SSRF to internal CIDRs.",
    "GITEA-AUTH-001": "REQUIRE_SIGNIN_VIEW = false or weak PASSWORD_HASH_ALGO (md5/sha1/sha256).",
}


def _get(cp: configparser.ConfigParser, sec: str, opt: str, fallback: str = "") -> str:
    return cp.get(sec, opt, fallback=fallback).strip().strip('"').strip("'")


def _is_internal_cidr(tok: str) -> bool:
    try:
        net = ipaddress.ip_network(tok, strict=False)
        return net.is_private or net.is_loopback or net.is_link_local or net.is_unspecified
    except ValueError:
        return False


def audit_gitea_ini(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    cp = configparser.ConfigParser(interpolation=None)
    cp.read_string(text)

    sk = _get(cp, "security", "SECRET_KEY")
    if not sk or len(sk) < 16 or sk.lower() in ("changeme", "secret", "gitea"):
        findings.append({"rule_id": "GITEA-SEC-001", "severity": "CRITICAL", "line": 1,
                         "message": "Missing or weak [security] SECRET_KEY."})
    if _get(cp, "security", "INSTALL_LOCK", "false").lower() != "true":
        findings.append({"rule_id": "GITEA-SEC-001", "severity": "CRITICAL", "line": 1,
                         "message": "[security] INSTALL_LOCK is false or omitted (Gitea default is false)."})
    algo = _get(cp, "security", "PASSWORD_HASH_ALGO", "pbkdf2").lower()
    if algo in ("md5", "sha1", "sha256"):
        findings.append({"rule_id": "GITEA-AUTH-001", "severity": "HIGH", "line": 1,
                         "message": f"Weak PASSWORD_HASH_ALGO '{algo}'; use argon2 or pbkdf2."})

    if _get(cp, "server", "PROTOCOL", "https").lower() == "http":
        findings.append({"rule_id": "GITEA-TLS-001", "severity": "HIGH", "line": 1,
                         "message": "[server] PROTOCOL is plaintext http."})
    if _get(cp, "session", "COOKIE_SECURE", "true").lower() == "false":
        findings.append({"rule_id": "GITEA-TLS-001", "severity": "HIGH", "line": 1,
                         "message": "[session] COOKIE_SECURE is false."})

    if _get(cp, "service", "DISABLE_REGISTRATION", "false").lower() == "false":
        findings.append({"rule_id": "GITEA-REG-001", "severity": "MEDIUM", "line": 1,
                         "message": "[service] DISABLE_REGISTRATION is false (open registration)."})
    if _get(cp, "service", "REQUIRE_SIGNIN_VIEW", "true").lower() == "false":
        findings.append({"rule_id": "GITEA-AUTH-001", "severity": "MEDIUM", "line": 1,
                         "message": "[service] REQUIRE_SIGNIN_VIEW is false."})

    wh = _get(cp, "webhook", "ALLOWED_HOST_LIST", "external").lower()
    for tok in wh.split(","):
        t = tok.strip()
        if t in ("*", "private", "loopback") or _is_internal_cidr(t):
            findings.append({"rule_id": "GITEA-SSRF-001", "severity": "CRITICAL", "line": 1,
                             "message": f"[webhook] ALLOWED_HOST_LIST entry '{t}' permits SSRF to internal networks."})
            break
    if _get(cp, "webhook", "ALLOW_LOCALNETWORKS", "false").lower() == "true":
        findings.append({"rule_id": "GITEA-SSRF-001", "severity": "CRITICAL", "line": 1,
                         "message": "[webhook] ALLOW_LOCALNETWORKS = true permits SSRF."})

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
    ap = argparse.ArgumentParser(description="Audit Gitea app.ini security.")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    args = ap.parse_args(argv)
    findings = audit_gitea_ini(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings, str(args.config), "gitea-app-ini-security-auditor"), indent=2))
    else:
        print("\n".join(f"[{f['severity']}] {f['rule_id']}: {f['message']}" for f in findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
