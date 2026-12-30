"""Kong Gateway kong.conf Security Auditor CLI (Text/JSON/SARIF 2.1.0)."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0"}},
            "results": [
                {
                    "ruleId": f["rule_id"],
                    "level": "error" if f["severity"] in ("CRITICAL", "HIGH") else "warning",
                    "message": {"text": f["message"]},
                    "locations": [{"physicalLocation": {"artifactLocation": {"uri": target}, "region": {"startLine": max(1, int(f.get("line", 1)))}}}],
                }
                for f in findings
            ],
        }],
    }


def _parse_kong_conf(text: str) -> dict[str, tuple[str, int]]:
    cfg: dict[str, tuple[str, int]] = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip().lower()] = (v.strip(), idx)
    return cfg


def audit_kong_conf(text: str) -> list[dict]:
    cfg = _parse_kong_conf(text)
    findings: list[dict] = []

    if "admin_listen" in cfg:
        val, ln = cfg["admin_listen"]
        if re.search(r"(^|[\s,])(0\.0\.0\.0|\[::\]):", val):
            findings.append({"rule_id": "KONG-ADMIN-001", "severity": "CRITICAL", "line": ln,
                             "message": f"admin_listen binds wildcard interface ({val}), exposing unauthenticated Admin API."})
        if "http2" in val.lower():
            findings.append({"rule_id": "KONG-HTTP2-001", "severity": "HIGH", "line": ln,
                             "message": "admin_listen enables http2 (review CVE-2023-44487 / CVE-2026-49975 HTTP/2 DoS exposure)."})

    if "proxy_listen" in cfg:
        val, ln = cfg["proxy_listen"]
        if "http2" in val.lower():
            findings.append({"rule_id": "KONG-HTTP2-002", "severity": "MEDIUM", "line": ln,
                             "message": "proxy_listen enables http2 on untrusted listener (verify CVE-2026-49975 patch level)."})

    if "trusted_ips" in cfg:
        val, ln = cfg["trusted_ips"]
        if "0.0.0.0/0" in val or "::/0" in val:
            findings.append({"rule_id": "KONG-NET-001", "severity": "HIGH", "line": ln,
                             "message": f"trusted_ips trusts all networks ({val}), enabling X-Forwarded-* header spoofing."})

    if "pg_ssl" in cfg:
        val, ln = cfg["pg_ssl"]
        if val.lower() in ("off", "false", "0"):
            findings.append({"rule_id": "KONG-DB-001", "severity": "HIGH", "line": ln,
                             "message": "pg_ssl=off disables TLS encryption to PostgreSQL."})

    if "pg_ssl_verify" in cfg:
        val, ln = cfg["pg_ssl_verify"]
        if val.lower() in ("off", "false", "0"):
            findings.append({"rule_id": "KONG-DB-002", "severity": "HIGH", "line": ln,
                             "message": "pg_ssl_verify=off disables PostgreSQL TLS certificate verification."})

    if "ssl_protocols" in cfg:
        val, ln = cfg["ssl_protocols"]
        if any(tok.upper() in ("SSLV2", "SSLV3", "TLSV1", "TLSV1.0", "TLSV1.1") for tok in val.split()):
            findings.append({"rule_id": "KONG-TLS-001", "severity": "HIGH", "line": ln,
                             "message": f"ssl_protocols allows deprecated protocol ({val}); require TLSv1.2+."})

    if "lua_ssl_verify_depth" in cfg:
        val, ln = cfg["lua_ssl_verify_depth"]
        if val.isdigit() and int(val) == 0:
            findings.append({"rule_id": "KONG-TLS-002", "severity": "HIGH", "line": ln,
                             "message": "lua_ssl_verify_depth=0 weakens outbound TLS chain verification."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Kong Gateway kong.conf Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_kong_conf(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("kong-conf-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")


if __name__ == "__main__":
    main()
