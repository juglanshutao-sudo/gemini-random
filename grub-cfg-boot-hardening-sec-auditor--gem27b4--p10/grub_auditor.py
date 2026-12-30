#!/usr/bin/env python3
"""Linux GRUB2 grub.cfg / /etc/default/grub Boot Hardening Auditor (Batch 27 P10, V3)."""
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


def audit_grub(text: str) -> List[Finding]:
    findings: List[Finding] = []
    has_pbkdf2 = False
    has_superusers = False
    is_grub_cfg = False

    for ln, raw in enumerate(text.splitlines(), 1):
        s = strip_comment(raw)
        if not s:
            continue

        if re.match(r"^menuentry\b", s):
            is_grub_cfg = True

        if re.match(r"^set\s+superusers\s*=\s*['\"]?\S+", s):
            has_superusers = True

        if re.match(r"^password_pbkdf2\s+\S+\s+grub\.pbkdf2\.sha512\.", s):
            has_pbkdf2 = True
        elif re.match(r"^password\s+\S+\s+\S+", s):
            findings.append(Finding(
                "GRUB-001", "CRITICAL", ln,
                "Plaintext GRUB2 'password' directive detected instead of password_pbkdf2.",
                "Generate a PBKDF2-SHA512 hash using grub-mkpasswd-pbkdf2 and use password_pbkdf2."
            ))

        if re.search(r"\b(selinux=0|apparmor=0)\b", s):
            findings.append(Finding(
                "GRUB-002", "CRITICAL", ln,
                f"Mandatory Access Control disabled in kernel boot parameters: {s}",
                "Remove selinux=0 / apparmor=0 from GRUB_CMDLINE_LINUX."
            ))

        if re.search(r"\b(nokaslr|pti=off|mitigations=off|nopti|nospectre_v2)\b", s):
            findings.append(Finding(
                "GRUB-003", "HIGH", ln,
                f"Kernel CPU/memory exploit mitigation disabled in boot parameters: {s}",
                "Remove nokaslr, pti=off, and mitigations=off to preserve KASLR/KPTI/Spectre defenses."
            ))

        if re.search(r"\binit=/bin/(sh|bash)\b", s):
            findings.append(Finding(
                "GRUB-004", "CRITICAL", ln,
                "Kernel boot line invokes interactive root shell (init=/bin/sh or /bin/bash).",
                "Remove custom init=/bin/sh boot override immediately."
            ))

        m_to = re.match(r"^(?:set\s+timeout=|GRUB_TIMEOUT=)['\"]?(\d+)['\"]?", s)
        if m_to and int(m_to.group(1)) > 10:
            findings.append(Finding(
                "GRUB-006", "LOW", ln,
                f"Long GRUB boot timeout ({m_to.group(1)}s > 10s) widens physical boot-tampering window.",
                "Set GRUB_TIMEOUT=5 (or 0 on unattended servers)."
            ))

    if is_grub_cfg and not (has_pbkdf2 and has_superusers):
        findings.append(Finding(
            "GRUB-005", "HIGH", 1,
            "grub.cfg has menuentries without both 'set superusers' and 'password_pbkdf2' bootloader authentication (CIS 1.4.2).",
            "Configure set superusers and password_pbkdf2 in /etc/grub.d/40_custom and regenerate grub.cfg."
        ))
    return findings


def run_self_test() -> int:
    bad = """
set timeout="30" # too long
password root secret123
menuentry 'Linux' {
    linux /vmlinuz root=/dev/sda1 selinux=0 nokaslr init=/bin/sh
}
"""
    good = """
set timeout=5
set superusers="root"
password_pbkdf2 root grub.pbkdf2.sha512.10000.abcdef123456
menuentry 'Linux #1' --unrestricted {
    linux /vmlinuz root=/dev/sda1 apparmor=1 security=apparmor
}
"""
    fb = audit_grub(bad)
    fg = audit_grub(good)
    ids = {f.rule_id for f in fb}
    assert {"GRUB-001", "GRUB-002", "GRUB-003", "GRUB-004", "GRUB-005", "GRUB-006"}.issubset(ids), f"Missing: {ids}"
    assert len(fg) == 0, f"False positives on hardened grub.cfg: {fg}"
    print(f"[PASS] grub_auditor self-test passed ({len(fb)} findings on bad, 0 on hardened + quoted timeout & superusers check).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="GRUB2 Boot Hardening Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide a grub.cfg or /etc/default/grub path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_grub(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
