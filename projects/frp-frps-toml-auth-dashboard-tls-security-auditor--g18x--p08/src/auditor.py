"""Offline FRP frps.toml Security Auditor (V1)."""
from __future__ import annotations

import argparse
import ipaddress
import json
import sys
import tomllib
from pathlib import Path
from typing import Any, Dict, List

RULE_CATALOG = {
    "FRP-AUTH-001": "Missing or weak auth.token (<16 chars or default).",
    "FRP-TLS-001": "transport.tls.force is not enabled (clients may downgrade to cleartext).",
    "FRP-DASH-001": "webServer dashboard exposed on wildcard address or uses default/weak credentials.",
    "FRP-PORT-001": "allowPorts is empty/unrestricted (clients can bind arbitrary server ports).",
    "FRP-SSH-001": "sshTunnelGateway enabled without authorizedKeysFile (CVE-2026-73564 DoS surface).",
}

WEAK_TOKENS = {"12345678", "token", "password", "secret", "frp", "admin"}


def _is_wildcard(addr: str) -> bool:
    a = addr.strip().strip("[]")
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
        tok = str(auth.get("token", ""))
        if not tok or tok.lower() in WEAK_TOKENS or len(tok) < 16:
            findings.append({"rule_id": "FRP-AUTH-001", "severity": "CRITICAL", "line": 1,
                             "message": "Missing or weak auth.token (<16 chars)."})

    tls = (data.get("transport") or {}).get("tls") or {}
    if tls.get("force") is not True:
        findings.append({"rule_id": "FRP-TLS-001", "severity": "HIGH", "line": 1,
                         "message": "transport.tls.force is not true."})

    ws = data.get("webServer") or {}
    if ws:
        if _is_wildcard(str(ws.get("addr", "0.0.0.0"))):
            findings.append({"rule_id": "FRP-DASH-001", "severity": "HIGH", "line": 1,
                             "message": "webServer.addr bound to wildcard interface."})
        pw = str(ws.get("password", ""))
        if not pw or pw.lower() in WEAK_TOKENS or len(pw) < 12:
            findings.append({"rule_id": "FRP-DASH-001", "severity": "CRITICAL", "line": 1,
                             "message": "webServer.password is missing or weak."})

    if not data.get("allowPorts"):
        findings.append({"rule_id": "FRP-PORT-001", "severity": "MEDIUM", "line": 1,
                         "message": "allowPorts is not restricted."})

    ssh = data.get("sshTunnelGateway") or {}
    if ssh.get("bindPort") and not ssh.get("authorizedKeysFile"):
        findings.append({"rule_id": "FRP-SSH-001", "severity": "HIGH", "line": 1,
                         "message": "sshTunnelGateway enabled without authorizedKeysFile (CVE-2026-73564)."})

    return findings


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit FRP frps.toml security.")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)
    findings = audit_frps_toml(args.config.read_text(encoding="utf-8"))
    print(json.dumps(findings, indent=2) if args.format == "json" else "\n".join(f"[{f['severity']}] {f['rule_id']}: {f['message']}" for f in findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
