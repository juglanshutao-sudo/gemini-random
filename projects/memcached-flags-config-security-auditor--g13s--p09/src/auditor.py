#!/usr/bin/env python3
"""Memcached flags, /etc/memcached.conf, and systemd unit Security Auditor CLI."""
import argparse
import json
import re
import shlex
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    source: str
    flag: str
    remediation: str


def extract_tokens(text: str) -> List[str]:
    """Extract CLI flags from memcached.conf, systemd ExecStart, or raw argv string."""
    tokens: List[str] = []
    for raw in text.splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(";"):
            continue
        if s.lower().startswith("execstart="):
            cmd = s.split("=", 1)[1].strip()
            parts = shlex.split(cmd)
            if parts and "memcached" in parts[0]:
                parts = parts[1:]
            tokens.extend(parts)
        elif s.startswith("-"):
            tokens.extend(shlex.split(s))
    return tokens


def audit_memcached_config(text: str, source: str = "memcached.conf") -> List[Finding]:
    tokens = extract_tokens(text)
    findings: List[Finding] = []

    udp_port = None
    listen_addrs: List[str] = []
    user = None
    sasl_enabled = False
    tls_enabled = False
    disable_flush = False
    disable_dump = False
    ext_opts: List[str] = []

    i = 0
    while i < len(tokens):
        t = tokens[i]
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        if t in ("-U", "--udp-port") and nxt:
            udp_port = nxt
            i += 2
            continue
        if t in ("-l", "--listen") and nxt:
            listen_addrs.extend([a.strip() for a in nxt.split(",")])
            i += 2
            continue
        if t in ("-u", "--user") and nxt:
            user = nxt
            i += 2
            continue
        if t in ("-S", "--enable-sasl"):
            sasl_enabled = True
        elif t in ("-Z", "--enable-ssl"):
            tls_enabled = True
        elif t == "--disable-flush-all":
            disable_flush = True
        elif t in ("-X", "--disable-dumping"):
            disable_dump = True
        elif t in ("-o", "--extended") and nxt:
            ext_opts.extend([x.strip() for x in nxt.split(",")])
            i += 2
            continue
        i += 1

    # 1. UDP amplification risk (CVE-2018-1000115 class)
    if udp_port is None:
        findings.append(Finding("MEM-001", "HIGH", "UDP port not explicitly disabled (-U 0)",
                                source, "<missing -U 0>", "Pass '-U 0' to disable UDP and prevent DDoS amplification."))
    elif udp_port != "0":
        findings.append(Finding("MEM-001", "CRITICAL", f"UDP listener enabled on port {udp_port} (amplification risk)",
                                source, f"-U {udp_port}", "Set '-U 0' to disable UDP."))

    # 2. Public/wildcard listen address
    if not listen_addrs:
        findings.append(Finding("MEM-002", "CRITICAL", "No listen address specified (-l); defaults to all interfaces (0.0.0.0)",
                                source, "<missing -l>", "Bind explicitly to loopback ('-l 127.0.0.1') or a private VPC IP."))
    else:
        for addr in listen_addrs:
            host = addr.split(":")[0].strip("[]")
            if host in ("0.0.0.0", "::", "*", "INADDR_ANY"):
                findings.append(Finding("MEM-002", "CRITICAL", f"Memcached listens on wildcard address ({addr})",
                                        source, f"-l {addr}", "Bind to 127.0.0.1 or a private interface with firewalling."))

    non_loopback = (not listen_addrs) or any(
        a.split(":")[0].strip("[]") not in ("127.0.0.1", "::1", "localhost") for a in listen_addrs
    )

    # 3. Missing SASL on non-loopback
    if non_loopback and not sasl_enabled:
        findings.append(Finding("MEM-003", "HIGH", "Non-loopback Memcached lacks SASL authentication (-S)",
                                source, "<missing -S>", "Enable SASL authentication ('-S') or restrict binding to localhost."))

    # 4. Missing TLS on non-loopback
    if non_loopback and not tls_enabled:
        findings.append(Finding("MEM-004", "HIGH", "Non-loopback Memcached lacks TLS encryption (-Z)",
                                source, "<missing -Z>", "Enable TLS with '-Z -o ssl_chain_cert=...,ssl_key=...'"))

    # 5. Running as root
    if user is None or user == "root":
        findings.append(Finding("MEM-005", "HIGH", f"Memcached configured to run as '{user or 'unset/root'}'",
                                source, f"-u {user or '<unset>'}", "Drop privileges with '-u memcache' or '-u nobody'."))

    # 6. flush_all enabled
    if not disable_flush:
        findings.append(Finding("MEM-006", "MEDIUM", "flush_all command enabled (cache-wiping DoS risk)",
                                source, "<missing --disable-flush-all>", "Pass '--disable-flush-all' in production."))

    # 7. Dumping enabled
    if not disable_dump:
        findings.append(Finding("MEM-007", "LOW", "Key dumping (lru_crawler metadump) not disabled (-X)",
                                source, "<missing -X>", "Pass '-X' to disable cache key enumeration."))

    return findings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit Memcached flags/config/systemd unit for security risks.")
    parser.add_argument("config", help="Path to memcached.conf or systemd unit")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    p = Path(args.config)
    findings = audit_memcached_config(p.read_text(encoding="utf-8"), str(p))
    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.source}) {f.title}")
        if not findings:
            print("OK: No security findings detected.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
