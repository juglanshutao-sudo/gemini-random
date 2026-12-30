#!/usr/bin/env python3
"""Memcached flags, /etc/memcached.conf, and systemd unit Security Auditor CLI (V2)."""
import argparse
import ipaddress
import json
import shlex
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    file: str
    flag: str
    remediation: str


def extract_tokens_and_unit_user(text: str) -> Tuple[List[str], Optional[str]]:
    tokens: List[str] = []
    unit_user: Optional[str] = None
    # Join systemd line continuations
    merged = text.replace("\\\n", " ")
    for raw in merged.splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(";"):
            continue
        low = s.lower()
        if low.startswith("user="):
            unit_user = s.split("=", 1)[1].strip()
        elif low.startswith("execstart="):
            cmd = s.split("=", 1)[1].strip().lstrip("-+@!")
            parts = shlex.split(cmd)
            if parts and "memcached" in parts[0]:
                parts = parts[1:]
            tokens.extend(parts)
        elif s.startswith("-"):
            tokens.extend(shlex.split(s))
    return tokens, unit_user


def _parse_listen_host(addr: str) -> Tuple[str, bool]:
    """Parse Memcached -l entry (handles notls: prefix, IPv6 [::]:11211, IPv4 0.0.0.0:11211)."""
    notls = False
    a = addr.strip()
    if a.lower().startswith("notls:"):
        notls = True
        a = a[6:]
    if a.startswith("["):
        end = a.find("]")
        host = a[1:end] if end != -1 else a.strip("[]")
    elif a.count(":") == 1:
        host = a.split(":", 1)[0]
    else:
        host = a
    return host, notls


def _is_wildcard(host: str) -> bool:
    if host in ("0.0.0.0", "::", "*", "INADDR_ANY", ""):
        return True
    try:
        return ipaddress.ip_address(host).is_unspecified
    except ValueError:
        return False


def _is_loopback(host: str) -> bool:
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def audit_memcached_config(text: str, filename: str = "memcached.conf") -> List[Finding]:
    tokens, unit_user = extract_tokens_and_unit_user(text)
    findings: List[Finding] = []

    udp_port: Optional[str] = None
    listen_addrs: List[str] = []
    user: Optional[str] = None
    sasl_enabled = False
    tls_enabled = False
    disable_flush = False
    disable_dump = False
    ext_opts: Dict[str, str] = {}

    i = 0
    while i < len(tokens):
        t = tokens[i]
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        # Handle --flag=value and attached short flags (-l0.0.0.0, -U11211, -uroot, -o...)
        if t.startswith("--") and "=" in t:
            k, v = t.split("=", 1)
            if k == "--udp-port":
                udp_port = v
            elif k == "--listen":
                listen_addrs.extend([a.strip() for a in v.split(",") if a.strip()])
            elif k == "--user":
                user = v
            elif k == "--extended":
                for item in v.split(","):
                    if "=" in item:
                        ek, ev = item.split("=", 1)
                        ext_opts[ek.strip()] = ev.strip()
                    elif item.strip():
                        ext_opts[item.strip()] = "1"
            i += 1
            continue
        if len(t) > 2 and t[0] == "-" and t[1] in ("U", "l", "u", "o") and not t.startswith("--"):
            flag, val = t[:2], t[2:]
            if flag == "-U":
                udp_port = val
            elif flag == "-l":
                listen_addrs.extend([a.strip() for a in val.split(",") if a.strip()])
            elif flag == "-u":
                user = val
            elif flag == "-o":
                for item in val.split(","):
                    if "=" in item:
                        ek, ev = item.split("=", 1)
                        ext_opts[ek.strip()] = ev.strip()
            i += 1
            continue

        if t in ("-U", "--udp-port") and nxt:
            udp_port = nxt; i += 2; continue
        if t in ("-l", "--listen") and nxt:
            listen_addrs.extend([a.strip() for a in nxt.split(",") if a.strip()]); i += 2; continue
        if t in ("-u", "--user") and nxt:
            user = nxt; i += 2; continue
        if t in ("-S", "--enable-sasl"):
            sasl_enabled = True
        elif t in ("-Z", "--enable-ssl"):
            tls_enabled = True
        elif t == "--disable-flush-all":
            disable_flush = True
        elif t in ("-X", "--disable-dumping"):
            disable_dump = True
        elif t in ("-o", "--extended") and nxt:
            for item in nxt.split(","):
                if "=" in item:
                    ek, ev = item.split("=", 1)
                    ext_opts[ek.strip()] = ev.strip()
                elif item.strip():
                    ext_opts[item.strip()] = "1"
            i += 2; continue
        i += 1

    eff_user = user or unit_user

    # 1. UDP listener check
    if udp_port is None:
        findings.append(Finding("MEM-001", "MEDIUM", "UDP port not explicitly disabled (-U 0; default off only on Memcached >=1.5.6)",
                                filename, "<missing -U 0>", "Pass '-U 0' explicitly to guarantee UDP is disabled."))
    elif udp_port != "0":
        findings.append(Finding("MEM-001", "CRITICAL", f"UDP listener enabled on port {udp_port} (DDoS amplification / datagram risk)",
                                filename, f"-U {udp_port}", "Set '-U 0' to disable UDP."))

    # 2. Listen address & notls checks
    non_loopback = False
    if not listen_addrs:
        non_loopback = True
        findings.append(Finding("MEM-002", "CRITICAL", "No listen address (-l); defaults to all interfaces (0.0.0.0)",
                                filename, "<missing -l>", "Bind explicitly to loopback ('-l 127.0.0.1') or private VPC IP."))
    else:
        for addr in listen_addrs:
            host, is_notls = _parse_listen_host(addr)
            if _is_wildcard(host):
                non_loopback = True
                findings.append(Finding("MEM-002", "CRITICAL", f"Memcached listens on wildcard address ({addr})",
                                        filename, f"-l {addr}", "Bind to 127.0.0.1 or a private interface with firewalling."))
            elif not _is_loopback(host):
                non_loopback = True
            if is_notls and not _is_loopback(host):
                findings.append(Finding("MEM-008", "HIGH", f"Plaintext notls listener exposed on non-loopback ({addr})",
                                        filename, f"-l {addr}", "Restrict notls: listeners to loopback only."))

    # 3 & 4. SASL & TLS on non-loopback
    if non_loopback and not sasl_enabled:
        findings.append(Finding("MEM-003", "HIGH", "Non-loopback Memcached lacks SASL authentication (-S)",
                                filename, "<missing -S>", "Enable SASL ('-S') or restrict binding to loopback."))
    if non_loopback and not tls_enabled:
        findings.append(Finding("MEM-004", "HIGH", "Non-loopback Memcached lacks TLS encryption (-Z)",
                                filename, "<missing -Z>", "Enable TLS with '-Z -o ssl_chain_cert=...,ssl_key=...'"))

    # 5. TLS extended options inspection
    if tls_enabled:
        if ext_opts.get("ssl_verify_mode", "").lower() in ("0", "none"):
            findings.append(Finding("MEM-009", "HIGH", "TLS peer verification disabled (ssl_verify_mode=0)",
                                    filename, "-o ssl_verify_mode=0", "Set ssl_verify_mode=1 or 2 with a trusted CA."))
        if "ssl_chain_cert" not in ext_opts or "ssl_key" not in ext_opts:
            findings.append(Finding("MEM-009", "MEDIUM", "TLS enabled (-Z) without ssl_chain_cert/ssl_key in -o extended options",
                                    filename, "-Z", "Provide '-o ssl_chain_cert=<path>,ssl_key=<path>'."))

    # 6. Running as root
    if eff_user is None or eff_user == "root":
        findings.append(Finding("MEM-005", "HIGH", f"Memcached configured to run as '{eff_user or 'unset/root'}'",
                                filename, f"-u {eff_user or '<unset>'}", "Drop privileges with '-u memcache' or systemd User=memcache."))

    # 7 & 8. flush_all & dumping
    if not disable_flush:
        findings.append(Finding("MEM-006", "MEDIUM", "flush_all command enabled (cache-wiping DoS risk)",
                                filename, "<missing --disable-flush-all>", "Pass '--disable-flush-all' in production."))
    if not disable_dump:
        findings.append(Finding("MEM-007", "LOW", "Key dumping (lru_crawler metadump) not disabled (-X)",
                                filename, "<missing -X>", "Pass '-X' to disable cache key enumeration."))

    return findings


def to_sarif(findings: List[Finding]) -> dict:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": "memcached-security-auditor", "version": "2.0.0"}},
            "results": [{
                "ruleId": f.rule_id,
                "level": sev_map.get(f.severity, "warning"),
                "message": {"text": f"{f.title} ({f.flag}). {f.remediation}"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.file}}}]
            } for f in findings]
        }]
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit Memcached flags/config/systemd unit for security risks.")
    parser.add_argument("config", help="Path to memcached.conf or systemd unit")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"], default="HIGH")
    args = parser.parse_args(argv)

    try:
        text = Path(args.config).read_text(encoding="utf-8")
        findings = audit_memcached_config(text, str(args.config))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"Error auditing config: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings), indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.file}) {f.title}")
        if not findings:
            print("OK: No security findings detected.")
    order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "NONE": 99}
    return 1 if any(order.get(f.severity, 0) >= order[args.fail_on] for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
