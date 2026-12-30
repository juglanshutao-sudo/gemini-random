#!/usr/bin/env python3
"""Memcached Configuration Security Auditor (Batch 20 P05 — V3 Hardened)."""
import argparse
import json
import shlex
import sys
from pathlib import Path

LOOPBACKS = {"127.0.0.1", "localhost", "::1", "[::1]"}


def parse_memcached_conf(text: str):
    """Parse /etc/memcached.conf or CLI-style flags, including attached short args (-U0, -l127.0.0.1)."""
    flags = {}
    value_flags = {"-l", "-p", "-U", "-u", "-m", "-c", "-s", "-B", "-I", "-t", "-o", "-a"}
    bool_flags = {"-d", "-S", "-Z", "-k", "-M", "-v", "-vv"}
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        try:
            tokens = shlex.split(line)
        except ValueError:
            tokens = line.split()
        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if tok.startswith("--"):
                if "=" in tok:
                    k, v = tok.split("=", 1)
                    flags.setdefault(k, []).append(v)
                else:
                    flags.setdefault(tok, []).append("true")
                i += 1
            elif tok.startswith("-") and len(tok) >= 2:
                short = tok[:2]
                if short in value_flags:
                    if len(tok) > 2:
                        flags.setdefault(short, []).append(tok[2:])
                        i += 1
                    elif i + 1 < len(tokens):
                        flags.setdefault(short, []).append(tokens[i + 1])
                        i += 2
                    else:
                        flags.setdefault(short, []).append("")
                        i += 1
                elif tok in bool_flags:
                    flags.setdefault(tok, []).append("true")
                    i += 1
                else:
                    flags.setdefault(tok, []).append("true")
                    i += 1
            else:
                i += 1
    return flags


def _extract_host(addr: str) -> str:
    a = addr.strip()
    if a.startswith("["):
        end = a.find("]")
        return a[: end + 1] if end != -1 else a
    if a.count(":") == 1:
        return a.split(":", 1)[0]
    return a


def audit_memcached(text: str):
    flags = parse_memcached_conf(text)
    findings = []

    # Last-flag-wins semantics
    udp_vals = flags.get("-U", []) + flags.get("--udp-port", [])
    if not udp_vals:
        findings.append({"id": "MEM-001", "severity": "HIGH", "msg": "UDP port (-U 0) not explicitly disabled; risk of UDP reflection/amplification (CVE-2018-1000115)."})
    elif udp_vals[-1] != "0":
        findings.append({"id": "MEM-001", "severity": "CRITICAL", "msg": f"UDP listener enabled (-U {udp_vals[-1]}); disable with -U 0 to prevent DDoS amplification."})

    # Unix socket mode (-s) disables TCP binding
    has_unix_sock = bool(flags.get("-s"))
    listen_vals = flags.get("-l", []) + flags.get("--listen", [])
    if not has_unix_sock:
        if not listen_vals:
            findings.append({"id": "MEM-002", "severity": "CRITICAL", "msg": "No bind address (-l) specified; Memcached defaults to 0.0.0.0 (all interfaces)."})
        else:
            last_l = listen_vals[-1]
            hosts = [_extract_host(h) for h in last_l.split(",") if h.strip()]
            exposed = [h for h in hosts if h not in LOOPBACKS]
            if exposed:
                findings.append({"id": "MEM-002", "severity": "CRITICAL", "msg": f"Exposed on non-loopback interface(s): {', '.join(exposed)}. Bind to 127.0.0.1 or ::1."})

    user_vals = flags.get("-u", []) + flags.get("--user", [])
    if not user_vals or user_vals[-1] == "root":
        findings.append({"id": "MEM-003", "severity": "HIGH", "msg": "Memcached runs as root or missing -u <non-root user>."})

    has_sasl = "-S" in flags or "--enable-sasl" in flags
    has_tls = "-Z" in flags or "--enable-ssl" in flags
    if not has_sasl and not has_tls:
        findings.append({"id": "MEM-004", "severity": "MEDIUM", "msg": "Neither SASL (-S) nor TLS (-Z) authentication/encryption is enabled."})

    m_vals = flags.get("-m", []) + flags.get("--memory-limit", [])
    if not m_vals:
        findings.append({"id": "MEM-005", "severity": "MEDIUM", "msg": "Memory limit (-m) not explicitly configured."})
    else:
        try:
            mv = int(m_vals[-1])
            if mv <= 0 or mv > 65536:
                findings.append({"id": "MEM-005", "severity": "MEDIUM", "msg": f"Memory limit (-m {mv}) out of safe bounds (1..65536 MB)."})
        except ValueError:
            findings.append({"id": "MEM-005", "severity": "MEDIUM", "msg": f"Invalid memory limit (-m {m_vals[-1]})."})

    c_vals = flags.get("-c", []) + flags.get("--conn-limit", [])
    if c_vals:
        try:
            cv = int(c_vals[-1])
            if cv <= 0 or cv > 65535:
                findings.append({"id": "MEM-006", "severity": "LOW", "msg": f"Connection limit (-c {cv}) out of safe bounds (1..65535)."})
        except ValueError:
            findings.append({"id": "MEM-006", "severity": "LOW", "msg": f"Invalid connection limit (-c {c_vals[-1]})."})

    return findings


def self_test():
    bad = """
    # Insecure memcached.conf
    -d
    -p 11211
    -U 11211
    -l 0.0.0.0
    -u root
    -c 100000
    """
    good = """
    # Hardened memcached.conf
    -d
    -U0
    -l127.0.0.1
    -u memcache
    -S
    -Z
    -m 512
    -c 1024
    """
    unix_sock = "-d -U 0 -s /var/run/memcached.sock -u memcache -S -m 256 -c 512"
    override_safe = "-U 11211 -U 0 -l 0.0.0.0 -l 127.0.0.1 -u root -u memcache -S -m 256"
    bad_mem = "-U 0 -l 127.0.0.1 -u memcache -S -m 999999 -c -5"

    f_bad = audit_memcached(bad)
    f_good = audit_memcached(good)
    f_unix = audit_memcached(unix_sock)
    f_ovr = audit_memcached(override_safe)
    f_bmem = audit_memcached(bad_mem)

    assert len(f_bad) == 6, f"Expected 6 bad findings, got {f_bad}"
    assert len(f_good) == 0, f"Expected 0 good findings, got {f_good}"
    assert len(f_unix) == 0, f"Expected 0 unix-sock findings, got {f_unix}"
    assert len(f_ovr) == 0, f"Expected 0 override-safe findings, got {f_ovr}"
    assert {f["id"] for f in f_bmem} == {"MEM-005", "MEM-006"}, f"Unexpected bad_mem: {f_bmem}"
    print(json.dumps({"self_test": "PASS", "bad": len(f_bad), "good": len(f_good), "edge_cases": "PASS"}))


def main():
    ap = argparse.ArgumentParser(description="Memcached configuration security auditor")
    ap.add_argument("file", nargs="?", help="Path to memcached.conf")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.print_help()
        sys.exit(2)
    findings = audit_memcached(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings": findings}, indent=2, ensure_ascii=False))
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
