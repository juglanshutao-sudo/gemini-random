#!/usr/bin/env python3
"""Static security auditor for Dovecot dovecot.conf / conf.d/* IMAP/POP3 TLS and authentication."""

import re
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"INFO": "note", "LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def strip_inline_comment(line: str, markers=("#",)) -> str:
    in_sq = False
    in_dq = False
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif not in_sq and not in_dq:
            for m in markers:
                if line.startswith(m, i):
                    return line[:i].strip()
        i += 1
    return line.strip()


def to_sarif(tool_name: str, file_path: str, findings):
    rules = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "defaultConfiguration": {"level": SARIF_LEVEL.get(f["severity"], "warning")},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": file_path},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "rules": list(rules.values())}},
            "results": results,
        }],
    }


def cli_main(tool_name: str, audit_fn):
    import argparse, json, sys
    ap = argparse.ArgumentParser(description=tool_name)
    ap.add_argument("config_path", help="Path to configuration file")
    ap.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    ap.add_argument("--fail-on", choices=["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = ap.parse_args()
    p = Path(args.config_path)
    if not p.is_file():
        print(f"Error: file not found: {args.config_path}", file=sys.stderr)
        sys.exit(2)
    text = p.read_text(encoding="utf-8", errors="replace")
    findings = audit_fn(text)
    if args.format == "json":
        print(json.dumps({"tool": tool_name, "file": args.config_path, "findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, args.config_path, findings), indent=2))
    else:
        if not findings:
            print(f"[{tool_name}] PASS: 0 security findings in {args.config_path}")
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
    if args.fail_on != "NONE":
        thresh = SEV_ORDER[args.fail_on]
        if any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
            sys.exit(1)
    sys.exit(0)



def _parse_dovecot_kv(text: str) -> List[tuple]:
    """Parse Dovecot key=value lines tracking nested brace block context."""
    items = []
    block_stack: List[str] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = strip_inline_comment(raw, ("#",))
        if not line:
            continue
        if line.endswith("{"):
            header = line[:-1].strip().lower()
            block_stack.append(header)
            continue
        if line == "}":
            if block_stack:
                block_stack.pop()
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            key = k.strip().lower()
            val = v.strip().strip('"').strip("'")
            ctx = "/".join(block_stack)
            items.append((lineno, ctx, key, val))
    return items


def audit_dovecot_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    items = _parse_dovecot_kv(text)
    seen = {}

    for lineno, ctx, key, val in items:
        vlow = val.lower()
        if not ctx:
            seen[key] = (lineno, val)

        if key == "ssl" and vlow in ("no", "false", "0"):
            findings.append({"rule_id": "DOVECOT-TLS-001", "severity": "CRITICAL", "line": lineno,
                             "message": "ssl = no disables TLS encryption completely for IMAP/POP3."})
        elif key == "ssl" and vlow == "yes" and not ctx:
            findings.append({"rule_id": "DOVECOT-TLS-002", "severity": "MEDIUM", "line": lineno,
                             "message": "ssl = yes permits optional plaintext connections; prefer ssl = required."})

        if key == "disable_plaintext_auth" and vlow in ("no", "false", "0"):
            findings.append({"rule_id": "DOVECOT-AUTH-001", "severity": "CRITICAL", "line": lineno,
                             "message": "disable_plaintext_auth = no allows credentials over unencrypted channels."})

        if key in ("ssl_min_protocol", "ssl_protocols"):
            if re.search(r"(sslv2|sslv3|tlsv1(?:\.0)?(?!\.\d)|tlsv1\.1)", vlow) and not re.search(r"!(sslv2|sslv3|tlsv1)", vlow):
                findings.append({"rule_id": "DOVECOT-TLS-003", "severity": "HIGH", "line": lineno,
                                 "message": f"Weak TLS protocol allowed in {key} = {val}; enforce TLSv1.2 or TLSv1.3."})

        if key == "ssl_cipher_list":
            tokens = [t.strip() for t in val.split(":") if t.strip()]
            weak = [t for t in tokens if not t.startswith("!") and re.search(r"(null|anull|enull|md5|rc4|des|3des|export|low)", t, re.I)]
            if weak:
                findings.append({"rule_id": "DOVECOT-TLS-004", "severity": "HIGH", "line": lineno,
                                 "message": f"Weak SSL cipher tokens enabled in ssl_cipher_list: {', '.join(weak)}."})

        if key == "ssl_prefer_server_ciphers" and vlow in ("no", "false", "0"):
            findings.append({"rule_id": "DOVECOT-TLS-005", "severity": "LOW", "line": lineno,
                             "message": "ssl_prefer_server_ciphers = no lets clients choose weaker cipher suites."})

        if key == "auth_mechanisms":
            mechs = vlow.split()
            if "anonymous" in mechs:
                findings.append({"rule_id": "DOVECOT-AUTH-002", "severity": "CRITICAL", "line": lineno,
                                 "message": "ANONYMOUS SASL mechanism enabled in auth_mechanisms."})
            if "cram-md5" in mechs or "digest-md5" in mechs:
                findings.append({"rule_id": "DOVECOT-AUTH-003", "severity": "MEDIUM", "line": lineno,
                                 "message": f"Legacy MD5 auth mechanism in auth_mechanisms ({val}) requires plaintext/weak password storage."})

        if key == "auth_allow_cleartext" and vlow in ("yes", "true", "1"):
            findings.append({"rule_id": "DOVECOT-AUTH-004", "severity": "CRITICAL", "line": lineno,
                             "message": "auth_allow_cleartext = yes permits cleartext authentication."})

        if key == "port" and val in ("143", "110") and ("imap-login" in ctx or "pop3-login" in ctx):
            findings.append({"rule_id": "DOVECOT-NET-001", "severity": "MEDIUM", "line": lineno,
                             "message": f"Unencrypted port {val} enabled in {ctx}; disable (port = 0) if enforcing implicit TLS (993/995)."})

        if key == "auth_debug_passwords" and vlow in ("yes", "true", "1"):
            findings.append({"rule_id": "DOVECOT-LOG-001", "severity": "HIGH", "line": lineno,
                             "message": "auth_debug_passwords = yes logs user passwords in plaintext."})

    if "ssl" not in seen:
        findings.append({"rule_id": "DOVECOT-TLS-006", "severity": "HIGH", "line": 1,
                         "message": "Top-level ssl directive not explicitly set to required."})
    return findings


if __name__ == "__main__":
    cli_main("dovecot-conf-security-auditor", audit_dovecot_conf)
