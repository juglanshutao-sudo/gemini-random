"""Zabbix Server zabbix_server.conf Security Auditor CLI (Text/JSON/SARIF 2.1.0, V2)."""
from __future__ import annotations

import argparse
import ipaddress
import json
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


WEAK_CIPHER_TOKENS = ("RC4", "NULL", "MD5", "DES", "EXPORT", "ADH", "AECDH", "ANON")


def _strip_unquoted_comment(val: str) -> str:
    v = val.strip()
    if len(v) >= 2 and v[0] in ('"', "'"):
        q = v[0]
        end = v.find(q, 1)
        if end != -1:
            return v[1:end].strip()
    if "#" in v:
        v = v.split("#", 1)[0]
    return v.strip()


def _parse_zabbix_conf(text: str) -> dict[str, tuple[str, int]]:
    cfg: dict[str, tuple[str, int]] = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip().lower()] = (_strip_unquoted_comment(v), idx)
    return cfg


def _is_wildcard_ip(ip_str: str) -> bool:
    s = ip_str.strip().strip("[]")
    if s in ("*", "0.0.0.0", "::"):
        return True
    try:
        ip = ipaddress.ip_address(s)
        return ip.is_unspecified or (isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped and ip.ipv4_mapped.is_unspecified)
    except ValueError:
        return False


def audit_zabbix_conf(text: str) -> list[dict]:
    cfg = _parse_zabbix_conf(text)
    findings: list[dict] = []

    if "allowroot" in cfg and cfg["allowroot"][0] == "1":
        findings.append({"rule_id": "ZBX-PRIV-001", "severity": "CRITICAL", "line": cfg["allowroot"][1],
                         "message": "AllowRoot=1 allows Zabbix Server to run as root."})

    if "enableglobalscripts" in cfg and cfg["enableglobalscripts"][0] == "1":
        findings.append({"rule_id": "ZBX-RCE-001", "severity": "HIGH", "line": cfg["enableglobalscripts"][1],
                         "message": "EnableGlobalScripts=1 enables global script execution on Zabbix Server (default hardened to 0 in Zabbix 7.0+)."})

    has_vault = bool(cfg.get("vault", ("", 1))[0])
    if "dbpassword" in cfg:
        pw, ln = cfg["dbpassword"]
        if (not pw and not has_vault) or (pw and len(pw) < 12):
            findings.append({"rule_id": "ZBX-CRED-001", "severity": "HIGH", "line": ln,
                             "message": "DBPassword is empty (without Vault) or weak (< 12 chars); use Vault or strong secret."})

    if "vaulttoken" in cfg and cfg["vaulttoken"][0]:
        findings.append({"rule_id": "ZBX-CRED-002", "severity": "HIGH", "line": cfg["vaulttoken"][1],
                         "message": "VaultToken is hardcoded in zabbix_server.conf; pass via VAULT_TOKEN environment variable."})

    db_tls, ln = cfg.get("dbtlsconnect", ("", 1))
    if db_tls.lower() not in ("required", "verify_ca", "verify_full"):
        findings.append({"rule_id": "ZBX-TLS-001", "severity": "HIGH", "line": ln,
                         "message": "DBTLSConnect is not set to required/verify_ca/verify_full (database traffic unencrypted)."})

    if "listenip" in cfg:
        val, ln = cfg["listenip"]
        for tok in val.split(","):
            if _is_wildcard_ip(tok):
                findings.append({"rule_id": "ZBX-NET-001", "severity": "MEDIUM", "line": ln,
                                 "message": f"ListenIP contains wildcard address '{tok.strip()}'."})
                break

    if "tlscipherall" in cfg:
        val, ln = cfg["tlscipherall"]
        for tok in val.split(":"):
            t = tok.strip().upper()
            if not t or t.startswith(("!", "-")):
                continue  # Negated OpenSSL cipher token (e.g. !RC4, !MD5) is safe
            if any(w in t for w in WEAK_CIPHER_TOKENS):
                findings.append({"rule_id": "ZBX-TLS-002", "severity": "HIGH", "line": ln,
                                 "message": f"TLSCipherAll enables weak cipher token '{tok.strip()}'."})
                break

    if "alertscriptspath" in cfg and cfg["alertscriptspath"][0].startswith(("/tmp", "/var/tmp")):
        findings.append({"rule_id": "ZBX-FS-001", "severity": "HIGH", "line": cfg["alertscriptspath"][1],
                         "message": f"AlertScriptsPath points to world-writable temp directory ({cfg['alertscriptspath'][0]})."})

    return findings


def main():
    ap = argparse.ArgumentParser(description="Zabbix Server zabbix_server.conf Security Auditor")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    args = ap.parse_args()
    findings = audit_zabbix_conf(Path(args.path).read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps(findings, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif("zabbix-server-auditor", findings, args.path), indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")


if __name__ == "__main__":
    main()
