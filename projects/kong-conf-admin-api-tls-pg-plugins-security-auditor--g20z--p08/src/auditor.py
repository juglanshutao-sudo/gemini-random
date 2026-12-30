"""Kong Gateway kong.conf Security Auditor CLI (Text/JSON/SARIF 2.1.0, V2)."""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
from pathlib import Path


def to_sarif(tool_name: str, findings: list[dict], target: str) -> dict:
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0"}},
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
        v = v.strip()
        if len(v) >= 2 and ((v[0] == v[-1] == '"') or (v[0] == v[-1] == "'")):
            v = v[1:-1].strip()
        cfg[k.strip().lower()] = (v, idx)
    return cfg


def _has_wildcard_listener(val: str) -> bool:
    for entry in val.split(","):
        tok = entry.strip().split()[0] if entry.strip() else ""
        if not tok or tok.lower() == "off":
            continue
        host = tok
        if host.startswith("["):
            host = host[1:].split("]", 1)[0]
        elif ":" in host:
            host = host.rsplit(":", 1)[0]
        if host in ("*", "0.0.0.0", "::"):
            return True
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_unspecified or (isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped and ip.ipv4_mapped.is_unspecified):
                return True
        except ValueError:
            pass
    return False


def audit_kong_conf(text: str) -> list[dict]:
    cfg = _parse_kong_conf(text)
    findings: list[dict] = []

    for lkey, rid in [("admin_listen", "KONG-ADMIN-001"), ("admin_gui_listen", "KONG-ADMIN-002"), ("status_listen", "KONG-STATUS-001")]:
        if lkey in cfg:
            val, ln = cfg[lkey]
            if _has_wildcard_listener(val):
                sev = "CRITICAL" if lkey != "status_listen" else "MEDIUM"
                findings.append({"rule_id": rid, "severity": sev, "line": ln,
                                 "message": f"{lkey} binds wildcard interface ({val}), exposing control/status plane."})
            if lkey == "admin_listen" and re.search(r"\bhttp2\b", val, re.I):
                findings.append({"rule_id": "KONG-HTTP2-001", "severity": "HIGH", "line": ln,
                                 "message": "admin_listen enables http2 (review CVE-2023-44487 / CVE-2026-49975 HTTP/2 DoS exposure)."})

    if "proxy_listen" in cfg:
        val, ln = cfg["proxy_listen"]
        if re.search(r"\bhttp2\b", val, re.I):
            findings.append({"rule_id": "KONG-HTTP2-002", "severity": "MEDIUM", "line": ln,
                             "message": "proxy_listen enables http2 on untrusted listener (verify CVE-2026-49975 patch level)."})

    if "trusted_ips" in cfg:
        val, ln = cfg["trusted_ips"]
        for item in val.split(","):
            s = item.strip()
            if not s:
                continue
            try:
                net = ipaddress.ip_network(s, strict=False)
                if net.prefixlen <= 1:
                    findings.append({"rule_id": "KONG-NET-001", "severity": "HIGH", "line": ln,
                                     "message": f"trusted_ips trusts overly broad network '{s}', enabling X-Forwarded-* spoofing."})
                    break
            except ValueError:
                pass

    if "pg_ssl" in cfg and cfg["pg_ssl"][0].lower() in ("off", "false", "0"):
        findings.append({"rule_id": "KONG-DB-001", "severity": "HIGH", "line": cfg["pg_ssl"][1],
                         "message": "pg_ssl=off disables TLS encryption to PostgreSQL."})

    if "pg_ssl_verify" in cfg and cfg["pg_ssl_verify"][0].lower() in ("off", "false", "0"):
        findings.append({"rule_id": "KONG-DB-002", "severity": "HIGH", "line": cfg["pg_ssl_verify"][1],
                         "message": "pg_ssl_verify=off disables PostgreSQL TLS certificate verification."})

    if "pg_password" in cfg:
        pw, ln = cfg["pg_password"]
        if pw and not pw.startswith("{vault://") and len(pw) < 12:
            findings.append({"rule_id": "KONG-DB-003", "severity": "HIGH", "line": ln,
                             "message": "pg_password is a weak short plaintext password (< 12 chars); use Kong Vault reference."})

    if "ssl_protocols" in cfg:
        val, ln = cfg["ssl_protocols"]
        if any(tok.lower() in ("sslv2", "sslv3", "tlsv1", "tlsv1.0", "tlsv1.1") for tok in re.split(r"[\s,]+", val)):
            findings.append({"rule_id": "KONG-TLS-001", "severity": "HIGH", "line": ln,
                             "message": f"ssl_protocols allows deprecated protocol ({val}); require TLSv1.2+."})

    if "lua_ssl_verify_depth" in cfg:
        val, ln = cfg["lua_ssl_verify_depth"]
        try:
            if int(val) <= 0:
                findings.append({"rule_id": "KONG-TLS-002", "severity": "HIGH", "line": ln,
                                 "message": f"lua_ssl_verify_depth={val} weakens outbound TLS chain verification."})
        except ValueError:
            pass

    if "plugins" in cfg:
        val, ln = cfg["plugins"]
        toks = {t.strip().lower() for t in val.split(",")}
        risky = toks.intersection({"pre-function", "post-function", "serverless-functions"})
        if risky:
            findings.append({"rule_id": "KONG-PLUG-001", "severity": "HIGH", "line": ln,
                             "message": f"plugins enables arbitrary Lua execution ({', '.join(sorted(risky))}); restrict untrusted_lua."})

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
