#!/usr/bin/env python3
"""Offline HAProxy haproxy.cfg TLS, ACL & HTTP request-smuggling auditor (V2)."""
from __future__ import annotations
import argparse, json, pathlib, re, sys
from dataclasses import dataclass, asdict


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str


def _is_zero_timeout(line: str, kind: str) -> bool:
    m = re.search(rf"\btimeout\s+{kind}\s+(\S+)", line)
    if not m:
        return False
    return bool(re.fullmatch(r"0+(ms|s|m|h|d)?", m.group(1)))


def audit_haproxy(text: str) -> list[Finding]:
    findings: list[Finding] = []
    has_timeout_http_req = False
    has_timeout_client = False
    has_timeout_server = False
    section = ""
    stats_enabled_line = 0
    stats_has_auth = False

    def flush_stats():
        nonlocal stats_enabled_line, stats_has_auth
        if stats_enabled_line and not stats_has_auth:
            findings.append(Finding("HAP005", "HIGH", stats_enabled_line, f"HAProxy stats enabled in '{section}' without auth"))
        stats_enabled_line = 0
        stats_has_auth = False

    for idx, raw in enumerate(text.splitlines(), start=1):
        line = re.sub(r"#.*$", "", raw).strip()
        if not line:
            continue
        if re.match(r"^(global|defaults|frontend|backend|listen)\b", line):
            flush_stats()
            section = line
            continue

        if re.search(r"\bno\s+option\s+http-use-htx\b", line):
            findings.append(Finding("HAP001", "CRITICAL", idx, "'no option http-use-htx' disables HTX parser (HTTP request smuggling)"))
        if re.search(r"\boption\s+accept-invalid-http-request\b", line):
            findings.append(Finding("HAP002", "CRITICAL", idx, "'option accept-invalid-http-request' permits malformed headers"))

        # Order-independent TLS option check on both bind and server defaults
        if re.search(r"\bssl-default-(bind|server)-options\b", line):
            has_min = bool(re.search(r"ssl-min-ver\s+TLSv1\.[23]\b", line))
            has_no_legacy = all(re.search(rf"\b{tok}\b", line) for tok in ("no-sslv3", "no-tlsv10", "no-tlsv11"))
            if not (has_min or has_no_legacy):
                findings.append(Finding("HAP003", "HIGH", idx, "ssl-default options lack 'ssl-min-ver TLSv1.2' or all of no-sslv3/no-tlsv10/no-tlsv11"))
        if re.search(r"\b(force-sslv3|force-tlsv10|force-tlsv11)\b", line) or re.search(r"ssl-(min|max)-ver\s+(SSLv3|TLSv1\.0|TLSv1\.1)\b", line):
            findings.append(Finding("HAP003", "HIGH", idx, "Deprecated TLS protocol version (< TLSv1.2) configured"))

        if re.search(r"\bverify\s+none\b", line):
            findings.append(Finding("HAP004", "CRITICAL", idx, "'verify none' disables TLS certificate verification"))
        if re.search(r"\bstats\s+enable\b", line):
            stats_enabled_line = idx
        if re.search(r"\bstats\s+(auth|http-request\s+auth)\b", line):
            stats_has_auth = True
        if re.search(r"\bstats\s+admin\s+if\s+TRUE\b", line, re.IGNORECASE):
            findings.append(Finding("HAP010", "CRITICAL", idx, "'stats admin if TRUE' grants unrestricted admin control over HAProxy backends"))

        if re.search(r"\bstats\s+socket\b.*\blevel\s+admin\b", line):
            if re.search(r"\b(ipv4@|ipv6@)", line) and not re.search(r"(127\.0\.0\.1|::1)", line):
                findings.append(Finding("HAP006", "CRITICAL", idx, "Admin stats socket exposed on non-loopback TCP interface"))
            elif not re.search(r"\b(ipv4@|ipv6@)", line) and not re.search(r"\bmode\s+0?600\b", line):
                findings.append(Finding("HAP006", "HIGH", idx, "Unix admin stats socket lacks restrictive 'mode 600/0600'"))

        if re.search(r"\ballow-0rtt\b", line):
            findings.append(Finding("HAP007", "MEDIUM", idx, "TLS 1.3 'allow-0rtt' enabled; guard non-idempotent POST routes against replay"))

        for kind, flag in [("http-request", "req"), ("client", "cli"), ("server", "srv")]:
            if re.search(rf"\btimeout\s+{kind}\b", line):
                if _is_zero_timeout(line, kind):
                    findings.append(Finding("HAP008" if flag == "req" else "HAP009", "HIGH", idx, f"'timeout {kind} 0' disables timeout protection"))
                else:
                    if flag == "req": has_timeout_http_req = True
                    elif flag == "cli": has_timeout_client = True
                    else: has_timeout_server = True

    flush_stats()
    if not has_timeout_http_req:
        findings.append(Finding("HAP008", "MEDIUM", 1, "Missing non-zero 'timeout http-request'"))
    if not (has_timeout_client and has_timeout_server):
        findings.append(Finding("HAP009", "MEDIUM", 1, "Missing non-zero 'timeout client' or 'timeout server'"))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit HAProxy haproxy.cfg security")
    ap.add_argument("path", type=pathlib.Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_haproxy(args.path.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
