#!/usr/bin/env python3
"""Offline ISC BIND 9 named.conf hardening auditor targeting CVE-2026-80274 & CVE-2026-3593."""
import argparse, json, re, sys
from pathlib import Path

def to_sarif(tool_name: str, target: str, findings: list[dict]) -> dict:
    rules = {}
    results = []
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "name": f["title"],
                "shortDescription": {"text": f["title"]},
                "help": {"text": f["remediation"]},
                "properties": {"cve": f.get("cve", "")},
            }
        results.append({
            "ruleId": rid,
            "level": sev_map.get(f["severity"], "warning"),
            "message": {"text": f["detail"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": target},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "1.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def _strip_comments(text: str) -> str:
    # Quote-aware stripping for /* */, //, and # comments while preserving line count
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
        else:
            if ch == '"':
                in_str = True
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                i += 2
                while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                    if text[i] == "\n":
                        out.append("\n")
                    i += 1
                i += 2
            elif (ch == "/" and i + 1 < n and text[i + 1] == "/") or ch == "#":
                while i < n and text[i] != "\n":
                    i += 1
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def _ver_tuple(v: str):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", v)
    return tuple(int(x) for x in m.groups()) if m else None


def audit_config(text: str) -> list[dict]:
    findings = []
    ver_m = re.search(r"bind\s*(\d+\.\d+\.\d+)", text, re.IGNORECASE)
    if ver_m:
        ver_str = ver_m.group(1)
        vt = _ver_tuple(ver_str)
        if vt and vt < (9, 20, 29):
            findings.append({
                "rule_id": "BND-001", "severity": "CRITICAL", "cve": "CVE-2026-80274",
                "title": "BIND 9 < 9.20.29 vulnerable to unsigned NSEC DoS crash (CVE-2026-80274)",
                "detail": f"Detected BIND version {ver_str} (< 9.20.29).",
                "remediation": "Upgrade to BIND 9.20.29+ to remediate CVE-2026-80274 and CVE-2026-13321.",
                "line": 1,
            })

    clean = _strip_comments(text)
    for idx, line in enumerate(clean.splitlines(), 1):
        low = line.lower()
        if re.search(r"allow-recursion\s*\{[^}]*\bany\b", low):
            findings.append({
                "rule_id": "BND-002", "severity": "HIGH", "cve": "CWE-406",
                "title": "Open DNS recursion enabled (allow-recursion { any; })",
                "detail": f"Line {idx} permits recursive queries from any client (amplification/DoS risk).",
                "remediation": "Restrict allow-recursion to trusted internal ACLs only.",
                "line": idx,
            })
        if re.search(r"allow-transfer\s*\{[^}]*\bany\b", low):
            findings.append({
                "rule_id": "BND-003", "severity": "HIGH", "cve": "CWE-200",
                "title": "Unrestricted AXFR zone transfer (allow-transfer { any; })",
                "detail": f"Line {idx} allows any host to dump full DNS zone records.",
                "remediation": "Set `allow-transfer { none; };` or restrict to TSIG-authenticated secondaries.",
                "line": idx,
            })
        if re.search(r"dnssec-validation\s+no\s*;", low):
            findings.append({
                "rule_id": "BND-004", "severity": "HIGH", "cve": "CWE-345",
                "title": "DNSSEC validation explicitly disabled",
                "detail": f"Line {idx} sets `dnssec-validation no;`.",
                "remediation": "Set `dnssec-validation auto;`.",
                "line": idx,
            })
        if re.search(r"listen-on\b.*\bhttp\b", low):
            findings.append({
                "rule_id": "BND-005", "severity": "MEDIUM", "cve": "CVE-2026-3593",
                "title": "DNS-over-HTTPS (DoH) listener enabled",
                "detail": f"Line {idx} exposes BIND DoH listener (CVE-2026-3593 UAF surface on < 9.20.23).",
                "remediation": "Ensure BIND >= 9.20.29 or terminate DoH behind a hardened reverse proxy.",
                "line": idx,
            })
    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ISC BIND 9 named.conf Offline Hardening Auditor (CVE-2026-80274)")
    ap.add_argument("config_file", help="Path to named.conf")
    grp = ap.add_mutually_exclusive_group()
    grp.add_argument("--json", action="store_true")
    grp.add_argument("--sarif", action="store_true")
    args = ap.parse_args(argv)
    try:
        text = Path(args.config_file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading '{args.config_file}': {exc}", file=sys.stderr)
        return 1
    findings = audit_config(text)
    if args.sarif:
        print(json.dumps(to_sarif("bind9-named-auditor", args.config_file, findings), indent=2))
    elif args.json:
        print(json.dumps({"tool": "bind9-named-auditor", "target": args.config_file, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (L{f['line']}): {f['title']}")
    return 2 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
