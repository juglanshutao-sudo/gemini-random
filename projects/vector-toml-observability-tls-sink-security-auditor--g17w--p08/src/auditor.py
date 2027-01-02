"""Offline Datadog Vector vector.toml Security Auditor (V2 Red-Team Hardened)."""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

RULE_CATALOG = {
    "VECTOR-API-001": "Unauthenticated Vector GraphQL API bound to non-loopback address.",
    "VECTOR-TLS-001": "TLS verify_certificate or verify_hostname disabled.",
    "VECTOR-NET-001": "Sink sends telemetry over plaintext http:// to non-loopback host.",
    "VECTOR-CRED-001": "Hardcoded API key/token/password in vector.toml.",
    "VECTOR-FILE-001": "File sink uses dynamic {{ ... }} template path or sensitive/traversal path (CVE-2026-77621).",
    "VECTOR-EXEC-001": "exec/lua component introduces arbitrary code/command execution surface.",
}

STRICT_SECRET_RE = re.compile(r"^(\$\{[A-Za-z_][A-Za-z0-9_]*\}|SECRET\[[^\]]+\])$")
CRED_KEYS = {"api_key", "token", "password", "aws_secret_access_key", "secret_access_key", "bearer_token", "auth_token"}


def _is_loopback_host(host: str | None) -> bool:
    if not host:
        return False
    h = host.strip("[]").lower()
    if h == "localhost":
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


def audit_vector_toml(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    try:
        cfg = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return [{"rule_id": "VECTOR-PARSE-001", "severity": "HIGH", "line": 1, "message": f"Invalid TOML: {exc}"}]

    api = cfg.get("api", {})
    if isinstance(api, dict) and api.get("enabled") is True:
        addr = str(api.get("address", "127.0.0.1:8686")).strip()
        parsed_host = urlparse(f"//{addr}").hostname
        if not _is_loopback_host(parsed_host):
            findings.append({
                "rule_id": "VECTOR-API-001",
                "severity": "CRITICAL",
                "line": 1,
                "message": f"Unauthenticated Vector API enabled on non-loopback address '{addr}'.",
            })

    def _walk(node: Any, path: str) -> None:
        if not isinstance(node, dict):
            return
        tls = node.get("tls")
        if isinstance(tls, dict):
            if tls.get("verify_certificate") is False:
                findings.append({
                    "rule_id": "VECTOR-TLS-001",
                    "severity": "HIGH",
                    "line": 1,
                    "message": f"{path}.tls.verify_certificate=false disables certificate verification.",
                })
            if tls.get("verify_hostname") is False:
                findings.append({
                    "rule_id": "VECTOR-TLS-001",
                    "severity": "HIGH",
                    "line": 1,
                    "message": f"{path}.tls.verify_hostname=false disables hostname verification.",
                })
        comp_type = str(node.get("type", "")).lower()
        if comp_type in ("exec", "lua"):
            findings.append({
                "rule_id": "VECTOR-EXEC-001",
                "severity": "MEDIUM",
                "line": 1,
                "message": f"{path} uses type='{comp_type}' component; audit script/command inputs.",
            })
        if path.startswith("sinks.") and comp_type == "file":
            fp = str(node.get("path", ""))
            if "{{" in fp or ".." in fp or fp.startswith(("/etc", "/root", "/proc", "/sys", "/tmp")):
                findings.append({
                    "rule_id": "VECTOR-FILE-001",
                    "severity": "HIGH",
                    "line": 1,
                    "message": f"{path}.path='{fp}' risks templated path traversal or sensitive file write (CVE-2026-77621).",
                })
        for uk in ("uri", "endpoint"):
            if uk in node and isinstance(node[uk], str):
                u = node[uk].strip()
                p = urlparse(u)
                if p.scheme.lower() in ("http", "ws") and not _is_loopback_host(p.hostname):
                    findings.append({
                        "rule_id": "VECTOR-NET-001",
                        "severity": "HIGH",
                        "line": 1,
                        "message": f"{path}.{uk}='{u}' uses plaintext {p.scheme}:// to non-loopback host '{p.hostname}'.",
                    })
        for ck in CRED_KEYS:
            if ck in node and isinstance(node[ck], str):
                val = node[ck].strip()
                if val and not STRICT_SECRET_RE.match(val):
                    findings.append({
                        "rule_id": "VECTOR-CRED-001",
                        "severity": "HIGH",
                        "line": 1,
                        "message": f"{path}.{ck} appears hardcoded; use strict ${{ENV_VAR}} or SECRET[...].",
                    })
        for k, v in node.items():
            if isinstance(v, dict):
                _walk(v, f"{path}.{k}" if path else k)

    _walk(cfg, "")
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Datadog Vector vector.toml Security Auditor (V2)")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["json", "text"], default="json")
    args = ap.parse_args()
    findings = audit_vector_toml(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] L{f['line']} {f['rule_id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)


if __name__ == "__main__":
    main()
