#!/usr/bin/env python3
"""Linux sysctl.conf Kernel Hardening Auditor (Batch 26 P06, V3 hardened)."""
import argparse, json, sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    key: str
    value: str
    message: str
    remediation: str


def parse_sysctl(text: str) -> Tuple[Dict[str, Tuple[int, str]], List[Finding]]:
    kv: Dict[str, Tuple[int, str]] = {}
    parse_findings: List[Finding] = []
    for idx, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(";"):
            continue
        for c in ("#", ";"):
            if c in s:
                s = s.split(c, 1)[0].strip()
        if "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip().lstrip("-").strip()
        v = v.strip()
        if k in kv and kv[k][1] != v:
            parse_findings.append(Finding(
                "SYSCTL-010", "LOW", idx, k, v,
                f"Duplicate conflicting sysctl entry for {k} (previously {kv[k][1]} at line {kv[k][0]}).",
                f"Consolidate {k} to a single authoritative setting."
            ))
        kv[k] = (idx, v)
    return kv, parse_findings


def audit_sysctl(text: str) -> List[Finding]:
    kv, findings = parse_sysctl(text)

    def check_int(key: str, rule_id: str, sev: str, pred, msg: str, rem: str):
        if key not in kv:
            return
        ln, val = kv[key]
        try:
            iv = int(val)
        except ValueError:
            findings.append(Finding(
                "SYSCTL-011", "LOW", ln, key, val,
                f"Non-integer value '{val}' for numeric sysctl key {key}.",
                f"Verify {key} syntax and set an explicit integer value."
            ))
            return
        if pred(iv):
            findings.append(Finding(rule_id, sev, ln, key, val, msg, rem))

    check_int("kernel.randomize_va_space", "SYSCTL-001", "CRITICAL", lambda v: v < 2,
              "ASLR is disabled or incomplete (kernel.randomize_va_space < 2).",
              "Set kernel.randomize_va_space = 2.")
    check_int("kernel.kptr_restrict", "SYSCTL-002", "HIGH", lambda v: v < 1,
              "Kernel pointer addresses exposed via /proc (kernel.kptr_restrict = 0).",
              "Set kernel.kptr_restrict = 2.")
    for k in (
        "net.ipv4.conf.all.accept_redirects",
        "net.ipv4.conf.default.accept_redirects",
        "net.ipv6.conf.all.accept_redirects",
        "net.ipv6.conf.default.accept_redirects",
    ):
        check_int(k, "SYSCTL-003", "HIGH", lambda v: v != 0,
                  f"ICMP redirects accepted ({k} != 0), enabling MITM route injection.",
                  f"Set {k} = 0.")
    for k in (
        "net.ipv4.conf.all.accept_source_route",
        "net.ipv4.conf.default.accept_source_route",
        "net.ipv6.conf.all.accept_source_route",
        "net.ipv6.conf.default.accept_source_route",
    ):
        check_int(k, "SYSCTL-004", "HIGH", lambda v: v != 0,
                  f"Source-routed packets accepted ({k} != 0).",
                  f"Set {k} = 0.")
    for k in ("net.ipv4.ip_forward", "net.ipv6.conf.all.forwarding"):
        check_int(k, "SYSCTL-005", "MEDIUM", lambda v: v == 1,
                  f"IP packet forwarding enabled ({k} = 1) on non-router host.",
                  f"Disable {k} = 0 unless host is an intentional router/container node.")
    check_int("net.ipv4.tcp_syncookies", "SYSCTL-006", "HIGH", lambda v: v == 0,
              "TCP SYN cookies disabled (net.ipv4.tcp_syncookies = 0), risking SYN flood DoS.",
              "Set net.ipv4.tcp_syncookies = 1.")
    check_int("kernel.yama.ptrace_scope", "SYSCTL-007", "HIGH", lambda v: v == 0,
              "Unrestricted ptrace allows any user process to inspect sibling processes.",
              "Set kernel.yama.ptrace_scope = 1 (or 2 for admin-only).")
    check_int("kernel.unprivileged_bpf_disabled", "SYSCTL-008", "HIGH", lambda v: v == 0,
              "Unprivileged eBPF enabled, expanding kernel privilege-escalation attack surface.",
              "Set kernel.unprivileged_bpf_disabled = 1.")
    check_int("fs.protected_symlinks", "SYSCTL-009", "MEDIUM", lambda v: v == 0,
              "Symlink following protection disabled in world-writable sticky directories.",
              "Set fs.protected_symlinks = 1 and fs.protected_hardlinks = 1.")
    return findings


def run_self_test() -> int:
    bad = """
kernel.randomize_va_space = 0
kernel.kptr_restrict = 0
net.ipv4.conf.all.accept_redirects = 1
net.ipv4.conf.default.accept_redirects = 1
net.ipv6.conf.all.accept_redirects = 1
net.ipv4.conf.all.accept_source_route = 1
net.ipv4.tcp_syncookies = 0
kernel.yama.ptrace_scope = 0
kernel.unprivileged_bpf_disabled = 0
"""
    good = """
kernel.randomize_va_space = 2
kernel.kptr_restrict = 2
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv6.conf.all.accept_redirects = 0
net.ipv4.conf.all.accept_source_route = 0
net.ipv4.tcp_syncookies = 1
kernel.yama.ptrace_scope = 1
kernel.unprivileged_bpf_disabled = 1
fs.protected_symlinks = 1
"""
    f_bad = audit_sysctl(bad)
    f_good = audit_sysctl(good)
    assert len(f_bad) == 9, f"Expected 9 findings, got {len(f_bad)}"
    assert len(f_good) == 0, f"False positives on hardened sysctl: {f_good}"
    print(f"[PASS] sysctl_auditor self-test passed ({len(f_bad)} findings on bad incl. default/IPv6, 0 on hardened).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Linux sysctl.conf Kernel Hardening Auditor")
    ap.add_argument("path", nargs="?", help="Path to sysctl.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide a sysctl.conf path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_sysctl(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
