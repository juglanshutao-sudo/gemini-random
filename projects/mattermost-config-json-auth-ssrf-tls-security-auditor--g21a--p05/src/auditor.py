#!/usr/bin/env python3
"""Offline defensive Mattermost config.json security auditor (V2)."""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys
from pathlib import Path

RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def _is_true(val) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in ("true", "1", "yes")
    return False


def _is_risky_internal_token(tok: str) -> bool:
    t = tok.strip().lower().rstrip(".")
    if not t:
        return False
    if t == "localhost":
        return True
    try:
        net = ipaddress.ip_network(t, strict=False)
        if net.is_unspecified or net.is_loopback or net.is_link_local or net.is_private:
            return True
        if net.prefixlen == 0:
            return True
        for bad in ("169.254.0.0/16", "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "::1/128", "fe80::/10"):
            if net.version == ipaddress.ip_network(bad).version and net.overlaps(ipaddress.ip_network(bad)):
                return True
    except ValueError:
        if t.isdigit():
            try:
                ip = ipaddress.ip_address(int(t))
                return ip.is_loopback or ip.is_link_local or ip.is_private or ip.is_unspecified
            except ValueError:
                pass
    return False


def audit_mattermost_config(data: dict) -> list[dict]:
    findings: list[dict] = []
    svc = data.get("ServiceSettings") or {}
    pwd = data.get("PasswordSettings") or {}
    email = data.get("EmailSettings") or {}
    team = data.get("TeamSettings") or {}

    allowed = str(svc.get("AllowedUntrustedInternalConnections", "") or "")
    risky_toks = [tok for tok in allowed.split() if _is_risky_internal_token(tok)]
    if risky_toks:
        findings.append({
            "id": "MM-SSRF-001", "severity": "CRITICAL", "line": 1,
            "message": f"ServiceSettings.AllowedUntrustedInternalConnections permits risky internal targets: {', '.join(risky_toks)}",
        })

    if _is_true(svc.get("EnableInsecureOutgoingConnections")):
        findings.append({
            "id": "MM-TLS-002", "severity": "HIGH", "line": 1,
            "message": "ServiceSettings.EnableInsecureOutgoingConnections is true (disables TLS verification).",
        })

    site_url = str(svc.get("SiteURL", "") or "").strip().lower()
    if site_url.startswith("http://"):
        findings.append({
            "id": "MM-TLS-001", "severity": "HIGH", "line": 1,
            "message": "ServiceSettings.SiteURL uses plaintext http:// instead of https://.",
        })

    if str(svc.get("AllowCorsFrom", "") or "").strip() == "*":
        findings.append({
            "id": "MM-CORS-001", "severity": "MEDIUM", "line": 1,
            "message": "ServiceSettings.AllowCorsFrom is set to wildcard '*'.",
        })

    if _is_true(team.get("EnableOpenServer")):
        findings.append({
            "id": "MM-AUTH-001", "severity": "HIGH", "line": 1,
            "message": "TeamSettings.EnableOpenServer is true (unrestricted account creation).",
        })

    if "MinimumLength" in pwd:
        min_len = pwd["MinimumLength"]
        if type(min_len) is int and min_len < 10:
            findings.append({
                "id": "MM-AUTH-002", "severity": "MEDIUM", "line": 1,
                "message": f"PasswordSettings.MinimumLength is {min_len} (< 10).",
            })
        elif isinstance(min_len, str) and min_len.strip().isdigit() and int(min_len.strip()) < 10:
            findings.append({
                "id": "MM-AUTH-002", "severity": "MEDIUM", "line": 1,
                "message": f"PasswordSettings.MinimumLength is '{min_len}' (< 10).",
            })

    if "EnableMultifactorAuthentication" in svc and not _is_true(svc.get("EnableMultifactorAuthentication")):
        findings.append({
            "id": "MM-AUTH-003", "severity": "MEDIUM", "line": 1,
            "message": "ServiceSettings.EnableMultifactorAuthentication is disabled.",
        })

    if str(email.get("ConnectionSecurity", "") or "").strip().upper() == "NONE":
        findings.append({
            "id": "MM-TLS-003", "severity": "MEDIUM", "line": 1,
            "message": "EmailSettings.ConnectionSecurity is NONE (plaintext SMTP).",
        })
    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Offline Mattermost config.json security auditor")
    ap.add_argument("config", help="Path to config.json")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    ap.add_argument("--fail-on", choices=("LOW", "MEDIUM", "HIGH", "CRITICAL"), default=None)
    args = ap.parse_args()
    try:
        data = json.loads(Path(args.config).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        sys.exit(2)
    findings = audit_mattermost_config(data)
    if args.format == "json":
        print(json.dumps({"findings": findings}, indent=2))
    elif args.format == "sarif":
        sarif = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "mattermost-config-auditor"}}, "results": [
            {"ruleId": f["id"], "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
             "message": {"text": f["message"]}} for f in findings]}]}
        print(json.dumps(sarif, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    if args.fail_on and any(RANK[f["severity"]] >= RANK[args.fail_on] for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
