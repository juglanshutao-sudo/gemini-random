"""Offline FRP frps.toml Security Auditor (V2 Red-Team Hardened)."""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any, Dict, List

RULE_CATALOG = {
    "FRP-AUTH-001": "Missing/weak auth.token, fallback default, or incomplete OIDC configuration.",
    "FRP-TLS-001": "transport.tls.force is not enabled.",
    "FRP-DASH-001": "webServer dashboard exposed on wildcard, lacks TLS, or uses weak password.",
    "FRP-PORT-001": "allowPorts missing or allows full port range (1..65535).",
    "FRP-SSH-001": "sshTunnelGateway enabled without non-empty authorizedKeysFile (CVE-2026-73564).",
}

WEAK_TOKENS = {"12345678", "token", "password", "secret", "frp", "admin"}


def _is_env_ref_only(val: str) -> bool:
    return bool(re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}", val.strip()))


def _is_wildcard(addr: str) -> bool:
    a = addr.strip()
    if a in ("", "*"):
        return True
    if a.startswith("[") and "]" in a:
        a = a[1 : a.index("]")]
    elif a.count(":") == 1:
        a = a.rsplit(":", 1)[0]
    if a in ("", "*"):
        return True
    try:
        return ipaddress.ip_address(a).is_unspecified
    except ValueError:
        return False


def audit_frps_toml(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    data = tomllib.loads(text)

    auth = data.get("auth") or {}
    method = str(auth.get("method", "token")).lower()
    if method == "token":
        tok = str(auth.get("token", "")).strip()
        if not tok or (not _is_env_ref_only(tok) and (tok.lower() in WEAK_TOKENS or len(tok) < 16 or "${" in tok)):
            findings.append({"rule_id": "FRP-AUTH-001", "severity": "CRITICAL", "line": 1,
                             "message": "Missing, weak, or fallback-default auth.token."})
    elif method == "oidc":
        oidc = auth.get("oidc") or {}
        if not oidc.get("issuer") or not oidc.get("audience"):
            findings.append({"rule_id": "FRP-AUTH-001", "severity": "HIGH", "line": 1,
                             "message": "auth.method='oidc' missing required oidc.issuer or oidc.audience."})

    tls = (data.get("transport") or {}).get("tls") or {}
    if tls.get("force") is not True:
        findings.append({"rule_id": "FRP-TLS-001", "severity": "HIGH", "line": 1,
                         "message": "transport.tls.force is not true."})

    ws = data.get("webServer") or {}
    if ws:
        if _is_wildcard(str(ws.get("addr", "0.0.0.0"))):
            findings.append({"rule_id": "FRP-DASH-001", "severity": "HIGH", "line": 1,
                             "message": "webServer.addr bound to wildcard interface."})
        pw = str(ws.get("password", "")).strip()
        if not pw or (not _is_env_ref_only(pw) and (pw.lower() in WEAK_TOKENS or len(pw) < 12 or "${" in pw)):
            findings.append({"rule_id": "FRP-DASH-001", "severity": "CRITICAL", "line": 1,
                             "message": "webServer.password is missing or weak."})
        wtls = ws.get("tls") or {}
        if not str(wtls.get("certFile", "")).strip() or not str(wtls.get("keyFile", "")).strip():
            findings.append({"rule_id": "FRP-DASH-001", "severity": "MEDIUM", "line": 1,
                             "message": "webServer.tls certFile/keyFile not configured."})

    ap = data.get("allowPorts") or []
    if not ap:
        findings.append({"rule_id": "FRP-PORT-001", "severity": "MEDIUM", "line": 1,
                         "message": "allowPorts is not restricted."})
    else:
        for ent in ap:
            if isinstance(ent, dict) and ent.get("start") == 1 and ent.get("end") == 65535:
                findings.append({"rule_id": "FRP-PORT-001", "severity": "MEDIUM", "line": 1,
                                 "message": "allowPorts permits full range 1..65535."})

    ssh = data.get("sshTunnelGateway") or {}
    if ssh.get("bindPort") and not str(ssh.get("authorizedKeysFile", "")).strip():
        findings.append({"rule_id": "FRP-SSH-001", "severity": "HIGH", "line": 1,
                         "message": "sshTunnelGateway enabled without non-empty authorizedKeysFile (CVE-2026-73564)."})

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
    ap = argparse.ArgumentParser(description="Audit FRP frps.toml security.")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    args = ap.parse_args(argv)
    findings = audit_frps_toml(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings, str(args.config), "frp-frps-security-auditor"), indent=2))
    else:
        print("\n".join(f"[{f['severity']}] {f['rule_id']}: {f['message']}" for f in findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
