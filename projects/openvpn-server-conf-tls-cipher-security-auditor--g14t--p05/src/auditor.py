#!/usr/bin/env python3
"""OpenVPN server.conf / .ovpn TLS & cipher security auditor."""

import argparse
import json
import shlex
import sys
from pathlib import Path
from typing import Dict, List

WEAK_CIPHERS = {"BF-CBC", "DES-CBC", "DES-EDE3-CBC", "RC2-CBC", "CAST5-CBC", "NONE", "AES-128-CBC", "AES-256-CBC"}
WEAK_AUTHS = {"NONE", "MD5", "SHA1"}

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


def audit_openvpn(text: str) -> List[Dict]:
    findings: List[Dict] = []
    directives: Dict[str, List[tuple]] = {}
    in_inline = False

    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(";"):
            continue
        if s.startswith("</"):
            in_inline = False
            continue
        if s.startswith("<") and s.endswith(">"):
            tag = s[1:-1].strip().lower()
            directives.setdefault(f"inline_{tag}", []).append((lineno, []))
            in_inline = True
            continue
        if in_inline:
            continue
        try:
            parts = shlex.split(s, comments=True)
        except ValueError:
            parts = s.split()
        if not parts:
            continue
        key = parts[0].lower()
        directives.setdefault(key, []).append((lineno, parts[1:]))

    for ln, args in directives.get("cipher", []):
        c = args[0].upper() if args else ""
        if c in WEAK_CIPHERS or "CBC" in c or c == "NONE":
            sev = "CRITICAL" if c in ("NONE", "BF-CBC", "DES-CBC") else "HIGH"
            findings.append({"rule_id": "OVPN-CIPHER-001", "severity": sev, "line": ln, "message": f"Weak or legacy cipher '{c}' configured; migrate to AEAD data-ciphers (AES-256-GCM:CHACHA20-POLY1305)."})

    for ln, args in directives.get("data-ciphers", []):
        ciphers = [c.strip().upper() for c in ":".join(args).split(":") if c.strip()]
        bad = [c for c in ciphers if c in WEAK_CIPHERS or "CBC" in c or c == "NONE"]
        if bad:
            findings.append({"rule_id": "OVPN-CIPHER-002", "severity": "HIGH", "line": ln, "message": f"data-ciphers includes weak/CBC cipher(s): {', '.join(bad)}."})

    for ln, args in directives.get("data-ciphers-fallback", []):
        c = args[0].upper() if args else ""
        if c in WEAK_CIPHERS or "CBC" in c:
            findings.append({"rule_id": "OVPN-CIPHER-003", "severity": "MEDIUM", "line": ln, "message": f"Weak data-ciphers-fallback '{c}' permits downgrade to legacy CBC/Sweet32 ciphers."})

    for k in ("comp-lzo", "compress"):
        for ln, args in directives.get(k, []):
            val = args[0].lower() if args else ""
            if k == "comp-lzo" and val == "no":
                continue
            if k == "compress" and val in ("", "stub-v2", "migrate"):
                continue
            findings.append({"rule_id": "OVPN-COMP-001", "severity": "HIGH", "line": ln, "message": f"VPN compression '{k} {val}' enabled; vulnerable to VORACLE plaintext recovery attacks."})

    for ln, args in directives.get("auth", []):
        a = args[0].upper() if args else ""
        if a in WEAK_AUTHS:
            findings.append({"rule_id": "OVPN-AUTH-001", "severity": "CRITICAL" if a == "NONE" else "HIGH", "line": ln, "message": f"Weak HMAC digest 'auth {a}'; use SHA256 or SHA512."})

    has_tls_hardening = any(k in directives for k in ("tls-crypt", "tls-crypt-v2", "tls-auth", "inline_tls-crypt", "inline_tls-crypt-v2", "inline_tls-auth"))
    if not has_tls_hardening:
        findings.append({"rule_id": "OVPN-TLS-001", "severity": "HIGH", "line": 1, "message": "Missing tls-crypt/tls-crypt-v2/tls-auth control-channel protection against DoS and port scanning."})

    tls_min = directives.get("tls-version-min", [])
    if not tls_min:
        findings.append({"rule_id": "OVPN-TLS-002", "severity": "MEDIUM", "line": 1, "message": "tls-version-min not explicitly set; enforce at least 'tls-version-min 1.2'."})
    else:
        for ln, args in tls_min:
            if args and args[0] in ("1.0", "1.1"):
                findings.append({"rule_id": "OVPN-TLS-003", "severity": "HIGH", "line": ln, "message": f"Deprecated tls-version-min '{args[0]}'; require 1.2 or 1.3."})

    for ln, args in directives.get("script-security", []):
        try:
            lvl = int(args[0])
            if lvl >= 2:
                sev = "CRITICAL" if lvl >= 3 else "HIGH"
                findings.append({"rule_id": "OVPN-SCRIPT-001", "severity": sev, "line": ln, "message": f"script-security {lvl} allows external script execution (level 3 leaks passwords via env)."})
        except (ValueError, IndexError):
            pass

    for ln, _ in directives.get("duplicate-cn", []):
        findings.append({"rule_id": "OVPN-ID-001", "severity": "MEDIUM", "line": ln, "message": "duplicate-cn allows shared client certificates, weakening auditability and revocation."})

    for ln, _ in directives.get("client-to-client", []):
        findings.append({"rule_id": "OVPN-NET-001", "severity": "MEDIUM", "line": ln, "message": "client-to-client enables lateral movement between VPN clients bypassing host firewall rules."})

    is_server = "server" in directives or "mode" in directives
    if is_server and ("user" not in directives or "group" not in directives):
        findings.append({"rule_id": "OVPN-PRIV-001", "severity": "MEDIUM", "line": 1, "message": "OpenVPN server lacks 'user'/'group' privilege drop after initialization."})

    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("openvpn-auditor", audit_openvpn))
