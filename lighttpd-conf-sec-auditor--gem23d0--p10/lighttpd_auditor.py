#!/usr/bin/env python3
"""Lighttpd lighttpd.conf Web Server Security Hardening Auditor CLI (V3 hardened)."""
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from typing import List


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


def strip_comments(text: str) -> List[str]:
    out = []
    for raw in text.splitlines():
        in_dq = False
        buf = []
        i = 0
        while i < len(raw):
            ch = raw[i]
            if ch == "\\" and in_dq and i + 1 < len(raw):
                buf.append(raw[i:i+2])
                i += 2
                continue
            if ch == '"':
                in_dq = not in_dq
                buf.append(ch)
            elif ch == "#" and not in_dq:
                break
            else:
                buf.append(ch)
            i += 1
        out.append("".join(buf))
    return out


def audit_lighttpd(text: str) -> List[Finding]:
    lines = strip_comments(text)
    full = "\n".join(lines)
    findings: List[Finding] = []

    def line_of_pos(pos: int) -> int:
        return full.count("\n", 0, pos) + 1

    def find_line(pattern: str) -> int:
        rx = re.compile(pattern, re.I)
        for idx, ln in enumerate(lines, 1):
            if rx.search(ln):
                return idx
        return 0

    # LGT-001: Block-aware TLS check — pass if ssl.engine = "enable" exists in global or $SERVER["socket"] block
    has_ssl_enable = bool(re.search(r'ssl\.engine\s*=\s*"enable"', full, re.I))
    if not has_ssl_enable:
        findings.append(Finding("LGT-001", "CRITICAL", find_line(r'ssl\.engine'), "TLS is not enabled anywhere (no ssl.engine = \"enable\" found).", "Enable ssl.engine = \"enable\" on your HTTPS listener block."))

    # LGT-002: Check ALL MinProtocol occurrences across all blocks (including SSLv2)
    for m_proto in re.finditer(r'"MinProtocol"\s*=>\s*"([^"]+)"', full, re.I):
        proto = m_proto.group(1)
        if proto.upper() in ("SSLV2", "SSLV3", "TLSV1", "TLSV1.0", "TLSV1.1"):
            findings.append(Finding("LGT-002", "HIGH", line_of_pos(m_proto.start()), f"Weak TLS MinProtocol \"{proto}\".", "Set \"MinProtocol\" => \"TLSv1.2\" or \"TLSv1.3\"."))

    # LGT-003: Directory listing enabled
    if re.search(r'(?:dir-listing\.activate|server\.dir-listing)\s*=\s*"enable"', full, re.I):
        findings.append(Finding("LGT-003", "MEDIUM", find_line(r'dir-listing'), "Directory listing is enabled, exposing file trees.", "Set dir-listing.activate = \"disable\"."))

    # LGT-004: Running worker as root
    if re.search(r'server\.username\s*=\s*"root"', full, re.I):
        findings.append(Finding("LGT-004", "CRITICAL", find_line(r'server\.username'), "Lighttpd configured to run as root user.", "Set server.username = \"www-data\" (unprivileged user)."))

    # LGT-005: Server version/product banner disclosure
    m_tag = re.search(r'server\.tag\s*=\s*"([^"]*)"', full, re.I)
    if m_tag is None or "lighttpd" in m_tag.group(1).lower():
        findings.append(Finding("LGT-005", "LOW", find_line(r'server\.tag'), "server.tag is unset or exposes Lighttpd server identity/version.", "Set server.tag = \"webserver\" or empty string."))

    # LGT-006: Missing HSTS / X-Content-Type-Options / X-Frame-Options
    missing_hdrs = [h for h in ("Strict-Transport-Security", "X-Content-Type-Options", "X-Frame-Options") if not re.search(re.escape(h), full, re.I)]
    if missing_hdrs:
        findings.append(Finding("LGT-006", "MEDIUM", find_line(r'setenv\.add-response-header'), f"Missing HTTP security response headers: {', '.join(missing_hdrs)}.", "Configure setenv.add-response-header with HSTS, nosniff, and X-Frame-Options."))

    # LGT-007: mod_status exposed without IP conditional
    if re.search(r'"mod_status"', full, re.I) and not re.search(r'\$HTTP\["remoteip"\]', full, re.I):
        findings.append(Finding("LGT-007", "MEDIUM", find_line(r'"mod_status"'), "mod_status loaded without $HTTP[\"remoteip\"] access restriction.", "Restrict status.status-url to localhost/internal admin IPs."))

    return findings


def run_self_test() -> None:
    good_socket_conf = """
server.username = "www-data"
server.tag = "edge"
dir-listing.activate = "disable"
ssl.engine = "disable"
$SERVER["socket"] == ":443" {
  ssl.engine = "enable"
  ssl.openssl.ssl-conf-cmd = ("MinProtocol" => "TLSv1.3")
}
setenv.add-response-header = (
  "Strict-Transport-Security" => "max-age=63072000",
  "X-Content-Type-Options" => "nosniff",
  "X-Frame-Options" => "DENY"
)
"""
    assert len(audit_lighttpd(good_socket_conf)) == 0
    # Adversarial V3 checks from Reviewer #2
    second_weak = good_socket_conf + '\n$SERVER["socket"] == ":8443" { ssl.openssl.ssl-conf-cmd = ("MinProtocol" => "TLSv1.0") }\n'
    assert any(f.rule_id == "LGT-002" for f in audit_lighttpd(second_weak))
    sslv2_weak = good_socket_conf.replace("TLSv1.3", "SSLv2")
    assert any(f.rule_id == "LGT-002" for f in audit_lighttpd(sslv2_weak))
    print("PASS lighttpd_auditor V3 self-test: $SERVER['socket'] TLS, multi-MinProtocol & SSLv2 verified.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit lighttpd.conf for security hardening.")
    ap.add_argument("file", nargs="?", help="Path to lighttpd.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.file:
        ap.error("Provide a lighttpd.conf path or --self-test")
    with open(args.file, encoding="utf-8") as fh:
        findings = audit_lighttpd(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if (args.strict and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
