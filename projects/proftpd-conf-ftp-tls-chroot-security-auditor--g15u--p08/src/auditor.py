#!/usr/bin/env python3
"""Static security auditor for ProFTPD proftpd.conf (FTPS, chroot, RootLogin, Anonymous)."""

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



def audit_proftpd_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    in_anon = False
    in_write_limit = False
    has_default_root = False
    has_tls_engine_on = False
    has_tls_required_on = False

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = strip_inline_comment(raw, ("#",))
        if not line:
            continue
        low = line.lower()

        if low.startswith("<anonymous"):
            in_anon = True
            continue
        if low.startswith("</anonymous"):
            in_anon = False
            continue
        if re.match(r"^<limit\s+.*\b(write|stor|appe|dele|mkd|rmd)\b", low):
            in_write_limit = True
            continue
        if low.startswith("</limit"):
            in_write_limit = False
            continue

        parts = line.split(None, 1)
        if not parts:
            continue
        key = parts[0].lower()
        val = parts[1].strip().strip('"').strip("'") if len(parts) > 1 else ""
        vlow = val.lower()

        if key == "rootlogin" and vlow in ("on", "yes", "true", "1"):
            findings.append({"rule_id": "PROFTPD-AUTH-001", "severity": "CRITICAL", "line": lineno,
                             "message": "RootLogin on allows direct root FTP authentication."})
        elif key == "defaultroot":
            has_default_root = True
            if val.strip() in ("/", "/*"):
                findings.append({"rule_id": "PROFTPD-CHROOT-001", "severity": "CRITICAL", "line": lineno,
                                 "message": f"DefaultRoot {val} exposes the entire host root filesystem."})
        elif key == "tlsengine" and vlow in ("on", "yes", "true", "1"):
            has_tls_engine_on = True
        elif key == "tlsrequired":
            if vlow in ("on", "yes", "true", "1", "auth+data"):
                has_tls_required_on = True
            elif vlow in ("off", "no", "false", "0"):
                findings.append({"rule_id": "PROFTPD-TLS-001", "severity": "HIGH", "line": lineno,
                                 "message": "TLSRequired off permits unencrypted plaintext FTP credentials and data."})
        elif key == "tlsprotocol":
            if re.search(r"\b(sslv2|sslv3|tlsv1(?:\.0)?(?!\.\d)|tlsv1\.1)\b", vlow):
                findings.append({"rule_id": "PROFTPD-TLS-002", "severity": "HIGH", "line": lineno,
                                 "message": f"Weak TLSProtocol configured ({val}); restrict to TLSv1.2 TLSv1.3."})
        elif key == "tlsciphersuite":
            tokens = [t.strip() for t in val.split(":") if t.strip()]
            weak = [t for t in tokens if not t.startswith("!") and re.search(r"(null|anull|md5|rc4|des|3des|export|low)", t, re.I)]
            if weak:
                findings.append({"rule_id": "PROFTPD-TLS-003", "severity": "HIGH", "line": lineno,
                                 "message": f"Weak cipher tokens in TLSCipherSuite: {', '.join(weak)}."})
        elif key == "serverident" and vlow.startswith("on"):
            findings.append({"rule_id": "PROFTPD-INFO-001", "severity": "LOW", "line": lineno,
                             "message": "ServerIdent on leaks ProFTPD version banner; set ServerIdent off."})
        elif in_anon and in_write_limit and key == "allowall":
            findings.append({"rule_id": "PROFTPD-ANON-001", "severity": "CRITICAL", "line": lineno,
                             "message": "AllowAll inside <Anonymous> <Limit WRITE> allows anonymous file uploads/modification."})
        elif in_anon and key == "allowoverwrite" and vlow in ("on", "yes", "true", "1"):
            findings.append({"rule_id": "PROFTPD-ANON-002", "severity": "HIGH", "line": lineno,
                             "message": "AllowOverwrite on inside <Anonymous> block permits overwriting files anonymously."})

    if not has_default_root:
        findings.append({"rule_id": "PROFTPD-CHROOT-002", "severity": "HIGH", "line": 1,
                         "message": "DefaultRoot ~ is missing; authenticated users are not chrooted to home directories."})
    if not has_tls_engine_on:
        findings.append({"rule_id": "PROFTPD-TLS-004", "severity": "CRITICAL", "line": 1,
                         "message": "TLSEngine on is missing; FTPS encryption is disabled."})
    elif not has_tls_required_on:
        findings.append({"rule_id": "PROFTPD-TLS-005", "severity": "HIGH", "line": 1,
                         "message": "TLSEngine is enabled without TLSRequired on (plaintext fallback allowed)."})
    return findings


if __name__ == "__main__":
    cli_main("proftpd-conf-security-auditor", audit_proftpd_conf)
