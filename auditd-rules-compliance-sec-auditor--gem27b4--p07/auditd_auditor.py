#!/usr/bin/env python3
"""Linux auditd audit.rules CIS Compliance Auditor (Batch 27 P07, V3)."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import List


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


def audit_rules(text: str) -> List[Finding]:
    findings: List[Finding] = []
    has_immutable = False
    has_passwd_watch = False
    has_shadow_watch = False
    has_sudoers_watch = False
    has_execve = False
    buf_size = None
    buf_line = 0

    for ln, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if "#" in s:
            s = s.split("#", 1)[0].strip()

        if re.match(r"^-e\s+2(?:\s|$)", s):
            has_immutable = True
        if re.match(r"^-e\s+0(?:\s|$)", s):
            findings.append(Finding(
                "AUD-001", "CRITICAL", ln,
                "Audit subsystem explicitly disabled (-e 0).",
                "Set -e 2 at the end of audit.rules to lock audit configuration."
            ))
        if re.match(r"^-f\s+0(?:\s|$)", s):
            findings.append(Finding(
                "AUD-002", "HIGH", ln,
                "Audit failure mode set to silent ignore (-f 0).",
                "Use -f 1 (printk) or -f 2 (panic for high-assurance systems)."
            ))
        m_b = re.match(r"^-b\s+(\d+)(?:\s|$)", s)
        if m_b:
            buf_size = int(m_b.group(1))
            buf_line = ln
        if re.search(r"(?:-w\s+|path=)/etc/passwd(?:\s|$)", s):
            has_passwd_watch = True
        if re.search(r"(?:-w\s+|path=)/etc/shadow(?:\s|$)", s):
            has_shadow_watch = True
        if re.search(r"(?:-w\s+|path=)/etc/sudoers(?:\s|$)", s):
            has_sudoers_watch = True
        if re.search(r"-S\s+[^\s]*(?:execve|execveat)(?:,|\s|$)", s):
            has_execve = True

    if not has_immutable:
        findings.append(Finding(
            "AUD-003", "HIGH", 1,
            "Missing immutable lock flag (-e 2); attackers with root can tamper with audit rules at runtime.",
            "Append '-e 2' as the final directive in /etc/audit/rules.d/99-finalize.rules."
        ))
    if not (has_passwd_watch and has_shadow_watch):
        findings.append(Finding(
            "AUD-004", "HIGH", 1,
            "Missing identity file watches for /etc/passwd and/or /etc/shadow (CIS 4.1.4).",
            "Add '-w /etc/passwd -p wa -k identity' and '-w /etc/shadow -p wa -k identity'."
        ))
    if not has_sudoers_watch:
        findings.append(Finding(
            "AUD-005", "HIGH", 1,
            "Missing privilege-scope watch for /etc/sudoers (CIS 4.1.15).",
            "Add '-w /etc/sudoers -p wa -k scope' and '-w /etc/sudoers.d/ -p wa -k scope'."
        ))
    if not has_execve:
        findings.append(Finding(
            "AUD-006", "MEDIUM", 1,
            "No execve/execveat syscall auditing rule detected for command execution telemetry.",
            "Add '-a always,exit -F arch=b64 -S execve,execveat -k exec_log'."
        ))
    if buf_size is None:
        findings.append(Finding(
            "AUD-007", "MEDIUM", 1,
            "No explicit audit backlog buffer (-b) configured; kernel default (64) risks event loss.",
            "Set '-b 8192' or higher."
        ))
    elif buf_size < 8192:
        findings.append(Finding(
            "AUD-007", "MEDIUM", buf_line,
            f"Small audit backlog buffer (-b {buf_size} < 8192) risks dropping events under burst load.",
            "Set '-b 8192' or higher."
        ))
    return findings


def run_self_test() -> int:
    bad = """
-D
-f 0
-e 0
-w /etc/passwd- -p wa -k fake
"""
    good = """
-D
-b 8192
-f 1
-w /etc/passwd -p wa -k identity
-w /etc/shadow -p wa -k identity
-w /etc/sudoers -p wa -k scope
-a always,exit -F arch=b64 -S execveat -k exec_log
-e 2
"""
    fb = audit_rules(bad)
    fg = audit_rules(good)
    ids = {f.rule_id for f in fb}
    assert {"AUD-001", "AUD-002", "AUD-003", "AUD-004", "AUD-005", "AUD-006", "AUD-007"}.issubset(ids), f"Missing: {ids}"
    assert len(fg) == 0, f"False positives on hardened audit.rules: {fg}"
    print(f"[PASS] auditd_auditor self-test passed ({len(fb)} findings on bad, 0 on hardened + exact path & missing -b & execveat).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="auditd audit.rules CIS Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide an audit.rules path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_rules(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
