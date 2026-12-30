#!/usr/bin/env python3
"""vsftpd.conf FTP/FTPS security configuration auditor."""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def to_sarif(tool_name: str, findings: list, filepath: str) -> dict:
    rules = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "properties": {"severity": f["severity"]},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": filepath},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def run_cli(tool_name: str, audit_fn, argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} security configuration auditor")
    parser.add_argument("config_file", help="Path to configuration file to audit")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = parser.parse_args(argv)
    p = Path(args.config_file)
    if not p.is_file():
        print(f"Error: file not found: {args.config_file}", file=sys.stderr)
        return 2
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        findings = audit_fn(text)
    except Exception as exc:
        print(f"Error parsing {args.config_file}: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps({"file": str(p), "findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, findings, str(p)), indent=2))
    else:
        if not findings:
            print(f"[OK] {p}: no security issues detected.")
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")

    if args.fail_on:
        thresh = SEV_ORDER[args.fail_on]
        if any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
            return 1
    return 0


def _is_yes(val: str) -> bool:
    return val.strip().upper() in ("YES", "TRUE", "1")


def _is_no(val: str) -> bool:
    return val.strip().upper() in ("NO", "FALSE", "0")


def audit_vsftpd(text: str) -> List[Dict]:
    findings: List[Dict] = []
    cfg: Dict[str, tuple] = {}

    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        cfg[k.strip().lower()] = (lineno, v.strip())

    if "anonymous_enable" in cfg and _is_yes(cfg["anonymous_enable"][1]):
        findings.append({"rule_id": "VSFTPD-ANON-001", "severity": "CRITICAL", "line": cfg["anonymous_enable"][0], "message": "anonymous_enable=YES permits unauthenticated FTP access."})
    if "anon_upload_enable" in cfg and _is_yes(cfg["anon_upload_enable"][1]):
        findings.append({"rule_id": "VSFTPD-ANON-002", "severity": "CRITICAL", "line": cfg["anon_upload_enable"][0], "message": "anon_upload_enable=YES allows unauthenticated file uploads."})

    ssl_on = "ssl_enable" in cfg and _is_yes(cfg["ssl_enable"][1])
    if not ssl_on:
        ln = cfg["ssl_enable"][0] if "ssl_enable" in cfg else 1
        findings.append({"rule_id": "VSFTPD-TLS-001", "severity": "CRITICAL", "line": ln, "message": "ssl_enable is not YES; FTP credentials and data are transmitted in cleartext."})
    else:
        for opt in ("force_local_logins_ssl", "force_local_data_ssl"):
            if opt not in cfg or _is_no(cfg[opt][1]):
                ln = cfg[opt][0] if opt in cfg else cfg["ssl_enable"][0]
                findings.append({"rule_id": "VSFTPD-TLS-002", "severity": "HIGH", "line": ln, "message": f"{opt} is not YES; local users can fall back to plaintext FTP."})

    for old_proto in ("ssl_sslv2", "ssl_sslv3"):
        if old_proto in cfg and _is_yes(cfg[old_proto][1]):
            findings.append({"rule_id": "VSFTPD-TLS-003", "severity": "CRITICAL", "line": cfg[old_proto][0], "message": f"Broken protocol {old_proto}=YES enabled."})
    if "ssl_ciphers" in cfg:
        ln, ciph = cfg["ssl_ciphers"]
        if any(bad in ciph.upper() for bad in ("RC4", "DES", "MD5", "NULL", "EXPORT")):
            findings.append({"rule_id": "VSFTPD-TLS-004", "severity": "HIGH", "line": ln, "message": f"Weak ssl_ciphers '{ciph}'; restrict to HIGH:!aNULL:!MD5:!RC4."})

    if "chroot_local_user" not in cfg or _is_no(cfg["chroot_local_user"][1]):
        ln = cfg["chroot_local_user"][0] if "chroot_local_user" in cfg else 1
        findings.append({"rule_id": "VSFTPD-CHROOT-001", "severity": "HIGH", "line": ln, "message": "chroot_local_user is not YES; authenticated users can browse the host filesystem."})
    if "allow_writeable_chroot" in cfg and _is_yes(cfg["allow_writeable_chroot"][1]):
        findings.append({"rule_id": "VSFTPD-CHROOT-002", "severity": "MEDIUM", "line": cfg["allow_writeable_chroot"][0], "message": "allow_writeable_chroot=YES weakens chroot containment (writable root risk)."})

    if "xferlog_enable" not in cfg or _is_no(cfg["xferlog_enable"][1]):
        ln = cfg["xferlog_enable"][0] if "xferlog_enable" in cfg else 1
        findings.append({"rule_id": "VSFTPD-LOG-001", "severity": "LOW", "line": ln, "message": "xferlog_enable is not YES; file transfers are not audited."})

    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("vsftpd-auditor", audit_vsftpd))
