#!/usr/bin/env python3
"""Linux /etc/hosts.allow & /etc/hosts.deny TCP Wrappers Security Auditor (Batch 28 P06, V3)."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


def strip_comment(line: str) -> str:
    in_sq = False
    in_dq = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "#" and not in_sq and not in_dq:
            return line[:i].strip()
    return line.strip()


def split_colon_outside_brackets(s: str) -> List[str]:
    parts: List[str] = []
    buf: List[str] = []
    depth = 0
    for ch in s:
        if ch == "[":
            depth += 1
            buf.append(ch)
        elif ch == "]" and depth > 0:
            depth -= 1
            buf.append(ch)
        elif ch == ":" and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf).strip())
    return parts


def logical_lines(text: str) -> List[Tuple[int, str]]:
    out: List[Tuple[int, str]] = []
    buf = ""
    start_ln = 0
    for ln, raw in enumerate(text.splitlines(), 1):
        s = strip_comment(raw)
        if not s and not buf:
            continue
        if not buf:
            start_ln = ln
        if s.endswith("\\"):
            buf += s[:-1].strip() + " "
        else:
            buf += s
            if buf.strip():
                out.append((start_ln, buf.strip()))
            buf = ""
    if buf.strip():
        out.append((start_ln, buf.strip()))
    return out


def audit_tcpwrapper(text: str, mode: str = "allow") -> List[Finding]:
    findings: List[Finding] = []
    has_default_deny = False

    for ln, s in logical_lines(text):
        parts = split_colon_outside_brackets(s)
        if len(parts) < 2:
            findings.append(Finding(
                "TCPW-001", "MEDIUM", ln,
                f"Malformed hosts.{mode} line missing ':' delimiter: {s}",
                "Use standard 'daemon_list : client_list [: shell_command]' syntax."
            ))
            continue

        daemons = parts[0]
        clients = parts[1]
        options = ":".join(parts[2:]) if len(parts) > 2 else ""

        if mode == "allow":
            if re.search(r"\bALL\b", clients, re.I):
                sev = "CRITICAL" if re.search(r"\bALL\b", daemons, re.I) else "HIGH"
                extra = " (even with EXCEPT, ALL permits the entire internet by default)" if re.search(r"\bEXCEPT\b", clients, re.I) else ""
                findings.append(Finding(
                    "TCPW-002", sev, ln,
                    f"Overly permissive hosts.allow rule grants '{daemons}' to ALL clients{extra}.",
                    "Restrict client_list to explicit internal CIDRs/IPs (e.g., 10.0.0.0/255.0.0.0)."
                ))
            if re.search(r"(?:0\.0\.0\.0/0\.0\.0\.0|0\.0\.0\.0/0\b|\[::\]/0\b)", clients):
                findings.append(Finding(
                    "TCPW-003", "HIGH", ln,
                    f"hosts.allow exposes '{daemons}' to 0.0.0.0/0 or [::]/0 (entire internet).",
                    "Replace wildcard subnets with specific trusted management CIDRs."
                ))
            if re.search(r"(^|[\s,])\.[a-z0-9.-]+", clients, re.I):
                findings.append(Finding(
                    "TCPW-004", "MEDIUM", ln,
                    f"Hostname/domain wildcard in client_list ('{clients}') relies on reverse DNS (spoofable).",
                    "Prefer explicit IP/CIDR allowlists and ensure PARANOID is denied in hosts.deny."
                ))
        else:
            if re.search(r"\bALL\b", daemons, re.I) and re.search(r"\bALL\b", clients, re.I) and not re.search(r"\bEXCEPT\b", clients, re.I):
                has_default_deny = True

        # Dangerous shell expansion in spawn/twist options (%h, %H, %c, %u, %n, %a, %d, %p)
        if options and re.search(r"\b(spawn|twist)\b", options, re.I):
            if re.search(r"(%[hHcunadp]|/tmp/|nc\s|bash\s+-i|sh\s+-c)", options):
                findings.append(Finding(
                    "TCPW-005", "CRITICAL", ln,
                    f"Unsafe spawn/twist command expansion in hosts.{mode}: {options}",
                    "Avoid passing untrusted %h/%H/%c/%u tokens to shell commands; use syslog or firewall logging."
                ))

    if mode == "deny" and not has_default_deny:
        findings.append(Finding(
            "TCPW-006", "HIGH", 1,
            "hosts.deny lacks unconditional default-deny policy ('ALL: ALL').",
            "Add 'ALL: ALL' to /etc/hosts.deny so only explicitly allowed hosts can connect."
        ))
    return findings


def run_self_test() -> int:
    bad_allow = """
all: all EXCEPT 10.0.0.1
sshd: [::]/0
sshd: .trusted.example.com : spawn /bin/echo '# %H' >> /var/log/access.log
"""
    good_allow = """
sshd: \\
    10.10.0.0/255.255.0.0, [2001:db8::1]/64
"""
    bad_deny = "ALL: ALL EXCEPT 10.0.0.1\n"
    good_deny = "ALL: ALL\n"

    fa = audit_tcpwrapper(bad_allow, "allow")
    fg = audit_tcpwrapper(good_allow, "allow")
    fd_bad = audit_tcpwrapper(bad_deny, "deny")
    fd_good = audit_tcpwrapper(good_deny, "deny")

    ids = {f.rule_id for f in fa + fd_bad}
    assert {"TCPW-002", "TCPW-003", "TCPW-004", "TCPW-005", "TCPW-006"}.issubset(ids), f"Missing: {ids}"
    assert len(fg) == 0 and len(fd_good) == 0, f"False positives: {fg} {fd_good}"
    print(f"[PASS] tcpwrapper_auditor self-test passed ({len(fa)+len(fd_bad)} findings on bad, 0 on hardened + IPv6/EXCEPT/continuation).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="TCP Wrappers hosts.allow / hosts.deny Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--mode", choices=["allow", "deny"], default="allow")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide a hosts.allow/hosts.deny path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_tcpwrapper(fh.read(), args.mode)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
