#!/usr/bin/env python3
"""OpenVPN server.conf / .ovpn TLS & cipher security auditor (V2 hardened)."""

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


def _strip_inline_comment(line: str, markers=("#",)) -> str:
    in_q = None
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_q:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_q:
                in_q = None
        else:
            if ch in ("'", '"'):
                in_q = ch
            else:
                for m in markers:
                    if line.startswith(m, i):
                        return line[:i].strip()
        i += 1
    return line.strip()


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
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules.values())}},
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



def _norm_key(tok: str) -> str:
    k = tok.lower()
    return k[2:] if k.startswith("--") else k


def _audit_directive_map(directives: Dict[str, List[tuple]], findings: List[Dict], prefix: str = ""):
    for ln, args in directives.get("cipher", []):
        c = args[0].upper() if args else ""
        if c in WEAK_CIPHERS or "CBC" in c or c == "NONE":
            sev = "CRITICAL" if c in ("NONE", "BF-CBC", "DES-CBC") else "HIGH"
            findings.append({"rule_id": "OVPN-CIPHER-001", "severity": sev, "line": ln, "message": f"{prefix}Weak or legacy cipher '{c}' configured; migrate to AEAD data-ciphers (AES-256-GCM:CHACHA20-POLY1305)."})

    for k in ("data-ciphers", "ncp-ciphers"):
        for ln, args in directives.get(k, []):
            ciphers = [c.strip().upper() for c in ":".join(args).split(":") if c.strip()]
            bad = [c for c in ciphers if c in WEAK_CIPHERS or "CBC" in c or c == "NONE"]
            if bad:
                findings.append({"rule_id": "OVPN-CIPHER-002", "severity": "HIGH", "line": ln, "message": f"{prefix}{k} includes weak/CBC cipher(s): {', '.join(bad)}."})

    for ln, args in directives.get("data-ciphers-fallback", []):
        c = args[0].upper() if args else ""
        if c in WEAK_CIPHERS or "CBC" in c:
            findings.append({"rule_id": "OVPN-CIPHER-003", "severity": "MEDIUM", "line": ln, "message": f"{prefix}Weak data-ciphers-fallback '{c}' permits downgrade to legacy CBC/Sweet32 ciphers."})

    for ln, _ in directives.get("ncp-disable", []):
        findings.append({"rule_id": "OVPN-CIPHER-004", "severity": "HIGH", "line": ln, "message": f"{prefix}ncp-disable disables AEAD cipher negotiation and forces legacy static cipher."})

    for k in ("comp-lzo", "compress"):
        for ln, args in directives.get(k, []):
            val = args[0].lower() if args else ""
            if k == "comp-lzo" and val == "no":
                continue
            if k == "compress" and val == "stub-v2":
                continue
            findings.append({"rule_id": "OVPN-COMP-001", "severity": "HIGH", "line": ln, "message": f"{prefix}VPN compression '{k} {val}'.strip() enabled; vulnerable to VORACLE plaintext recovery attacks."})

    for ln, args in directives.get("auth", []):
        a = args[0].upper() if args else ""
        if a in WEAK_AUTHS:
            findings.append({"rule_id": "OVPN-AUTH-001", "severity": "CRITICAL" if a == "NONE" else "HIGH", "line": ln, "message": f"{prefix}Weak HMAC digest 'auth {a}'; use SHA256 or SHA512."})


def audit_openvpn(text: str) -> List[Dict]:
    findings: List[Dict] = []
    directives: Dict[str, List[tuple]] = {}
    pushed: Dict[str, List[tuple]] = {}
    open_tag = None

    for lineno, raw in enumerate(text.splitlines(), 1):
        s_raw = raw.strip()
        if not s_raw:
            continue
        if open_tag is not None:
            if s_raw.lower() == f"</{open_tag}>":
                open_tag = None
            continue
        if s_raw.startswith("<") and s_raw.endswith(">") and not s_raw.startswith("</"):
            tag = s_raw[1:-1].strip().lower()
            directives.setdefault(f"inline_{tag}", []).append((lineno, []))
            open_tag = tag
            continue

        s = _strip_inline_comment(s_raw, markers=("#", ";"))
        if not s:
            continue
        try:
            parts = shlex.split(s)
        except ValueError:
            parts = s.split()
        if not parts:
            continue
        key = _norm_key(parts[0])
        args = parts[1:]
        directives.setdefault(key, []).append((lineno, args))

        if key == "push" and args:
            try:
                p_parts = shlex.split(args[0])
            except ValueError:
                p_parts = args[0].split()
            if p_parts:
                pushed.setdefault(_norm_key(p_parts[0]), []).append((lineno, p_parts[1:]))

    if open_tag is not None:
        findings.append({"rule_id": "OVPN-PARSE-001", "severity": "MEDIUM", "line": 1, "message": f"Unclosed inline block <{open_tag}> reached EOF; subsequent directives may have been ignored."})

    _audit_directive_map(directives, findings)
    if pushed:
        _audit_directive_map(pushed, findings, prefix="[pushed] ")

    has_tls_crypt = any(k in directives for k in ("tls-crypt", "tls-crypt-v2", "inline_tls-crypt", "inline_tls-crypt-v2"))
    has_tls_auth = any(k in directives for k in ("tls-auth", "inline_tls-auth"))
    if not has_tls_crypt and not has_tls_auth:
        findings.append({"rule_id": "OVPN-TLS-001", "severity": "HIGH", "line": 1, "message": "Missing tls-crypt/tls-crypt-v2/tls-auth control-channel protection against DoS and port scanning."})
    elif has_tls_auth and not has_tls_crypt:
        ln = directives.get("tls-auth", directives.get("inline_tls-auth", [(1, [])]))[0][0]
        findings.append({"rule_id": "OVPN-TLS-004", "severity": "LOW", "line": ln, "message": "tls-auth authenticates but does not encrypt control-channel metadata; consider migrating to tls-crypt or tls-crypt-v2."})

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

    is_server = "server" in directives or any(a and a[0].lower() == "server" for _, a in directives.get("mode", []))
    is_client = "client" in directives or "remote" in directives
    if is_server and ("user" not in directives or "group" not in directives):
        findings.append({"rule_id": "OVPN-PRIV-001", "severity": "MEDIUM", "line": 1, "message": "OpenVPN server lacks 'user'/'group' privilege drop after initialization."})
    if is_client and not is_server and not any(k in directives for k in ("remote-cert-tls", "verify-x509-name")):
        findings.append({"rule_id": "OVPN-MITM-001", "severity": "HIGH", "line": 1, "message": "Client profile missing 'remote-cert-tls server' or 'verify-x509-name' (vulnerable to client-cert MITM)."})

    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("openvpn-auditor", audit_openvpn))
