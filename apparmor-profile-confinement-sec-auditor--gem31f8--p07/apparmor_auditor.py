#!/usr/bin/env python3
"""Linux AppArmor (/etc/apparmor.d/*) MAC Profile Confinement Auditor.

V3 Hardened:
- Multi-capability rule parsing (`capability net_bind_service sys_admin,`)
- Profile headers with optional attachment paths (`profile name /path flags=(...) {`)
- Nested profile/hat stack tracking on `{` / `}`
- Glob-aware sensitive credential file detection (`/etc/shadow*`, `/etc/shado?`)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List


DANGEROUS_CAPS = {
    "sys_admin",
    "sys_ptrace",
    "dac_override",
    "dac_read_search",
    "sys_module",
    "sys_rawio",
    "setuid",
    "setgid",
}

UNCONFINED_EXEC_PERMS = {"ux", "Ux", "pux", "PUx", "cux", "CUx"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    profile: str
    line: int
    message: str
    remediation: str


def strip_aa_comment(raw: str) -> str:
    """Strip '#' comments while preserving '#include' directives and quoted strings."""
    s = raw.strip()
    if s.startswith("#include"):
        return s
    in_quote = False
    out: List[str] = []
    for ch in raw:
        if ch == '"':
            in_quote = not in_quote
        elif ch == "#" and not in_quote:
            break
        out.append(ch)
    return "".join(out).strip()


def _is_shadow_path(path: str) -> bool:
    return bool(
        re.match(r"^/etc/g?shado(?:w|\?|\*)", path)
        or path in ("/etc/shadow", "/etc/gshadow")
    )


def audit_apparmor(text: str) -> List[Finding]:
    findings: List[Finding] = []
    profile_stack: List[str] = []

    # Matches: `profile name [/attachment] [flags=(...)] {` OR `/path [flags=(...)] {` OR `^hat [flags=(...)] {`
    profile_header_re = re.compile(
        r"^(?:profile\s+)?([^\s{]+)(?:\s+(/[^\s{]+))?(?:\s+flags=\(([^)]+)\))?\s*\{"
    )
    file_rule_re = re.compile(
        r'^(?:audit\s+)?(?:owner\s+)?("[^"]+"|/\S+)\s+([A-Za-z]+)(?:\s*->\s*\S+)?\s*,'
    )

    for ln, raw in enumerate(text.splitlines(), start=1):
        line = strip_aa_comment(raw)
        if not line or line.startswith("#include") or line.startswith("include "):
            continue

        current_profile = profile_stack[-1] if profile_stack else "<global>"

        # Detect profile/subprofile/hat header & flags
        mh = profile_header_re.match(line)
        if mh and not line.startswith("deny "):
            prof_name = mh.group(1)
            profile_stack.append(prof_name)
            flags_str = mh.group(3) or ""
            flags = [f.strip().lower() for f in flags_str.split(",") if f.strip()]
            if "complain" in flags:
                findings.append(
                    Finding(
                        rule_id="AA-001",
                        severity="HIGH",
                        profile=prof_name,
                        line=ln,
                        message="Profile uses 'flags=(complain)', logging violations without enforcing confinement.",
                        remediation="Remove 'complain' from profile flags after testing to enforce MAC confinement.",
                    )
                )
            continue

        if line == "}":
            if profile_stack:
                profile_stack.pop()
            continue

        # Respect explicit deny rules (they restrict rather than grant)
        if re.match(r"^(?:audit\s+)?deny\b", line):
            continue

        # AA-002: Dangerous capabilities (single, multi-token, or bare)
        mc = re.match(r"^(?:audit\s+)?capability(?:\s+([a-z0-9_\s]+))?\s*,", line)
        if mc:
            caps_raw = (mc.group(1) or "").strip()
            if not caps_raw:
                findings.append(
                    Finding(
                        rule_id="AA-002",
                        severity="CRITICAL",
                        profile=current_profile,
                        line=ln,
                        message="Bare 'capability,' rule grants ALL Linux capabilities to the confined process.",
                        remediation="Grant only specific minimal capabilities needed by the service.",
                    )
                )
            else:
                for cap in caps_raw.split():
                    if cap in DANGEROUS_CAPS:
                        findings.append(
                            Finding(
                                rule_id="AA-002",
                                severity="CRITICAL",
                                profile=current_profile,
                                line=ln,
                                message=f"Dangerous capability '{cap}' granted, enabling container/host privilege escalation.",
                                remediation=f"Remove '{cap}' from capability rule or isolate privileged operations.",
                            )
                        )
            continue

        # AA-005: Raw/packet or unrestricted network
        mn = re.match(r"^(?:audit\s+)?network(?:\s+([a-z0-9_\s]+))?\s*,", line)
        if mn:
            args = (mn.group(1) or "").split()
            if not args:
                findings.append(
                    Finding(
                        rule_id="AA-005",
                        severity="MEDIUM",
                        profile=current_profile,
                        line=ln,
                        message="Bare 'network,' rule permits all socket families including raw/packet sockets.",
                        remediation="Restrict to required families/types (e.g., 'network inet stream,').",
                    )
                )
            elif "raw" in args or "packet" in args:
                findings.append(
                    Finding(
                        rule_id="AA-005",
                        severity="HIGH",
                        profile=current_profile,
                        line=ln,
                        message=f"Raw/packet network access granted: '{line}'.",
                        remediation="Remove 'raw'/'packet' network rules unless required for packet capture.",
                    )
                )
            continue

        # AA-006: Unrestricted mount or ptrace
        if re.match(r"^(?:audit\s+)?mount\s*,", line) or re.match(r"^(?:audit\s+)?ptrace\s*,", line):
            findings.append(
                Finding(
                    rule_id="AA-006",
                    severity="MEDIUM",
                    profile=current_profile,
                    line=ln,
                    message=f"Unrestricted privileged mediation rule: '{line}'.",
                    remediation="Scope mount/ptrace rules to explicit peer/fstype or remove them.",
                )
            )
            continue

        # File path rules: AA-003 & AA-004
        mf = file_rule_re.match(line)
        if mf:
            path = mf.group(1).strip('"')
            perms = mf.group(2)

            for ux_tok in UNCONFINED_EXEC_PERMS:
                if ux_tok in perms:
                    findings.append(
                        Finding(
                            rule_id="AA-004",
                            severity="HIGH",
                            profile=current_profile,
                            line=ln,
                            message=f"Unconfined execution transition '{perms}' on '{path}' allows escaping confinement.",
                            remediation="Replace ux/Ux/pux with confined 'ix', 'Px', or a dedicated child profile 'Cx'.",
                        )
                    )
                    break

            has_write = "w" in perms or "a" in perms
            if path in ("/**", "/*") and has_write:
                findings.append(
                    Finding(
                        rule_id="AA-003",
                        severity="CRITICAL",
                        profile=current_profile,
                        line=ln,
                        message=f"Root-wide write rule '{path} {perms},' nullifies filesystem confinement.",
                        remediation="Restrict write access to specific application data/log directories.",
                    )
                )
            elif (path.startswith("/etc/") or path in ("/etc/**", "/etc/*")) and has_write:
                findings.append(
                    Finding(
                        rule_id="AA-003",
                        severity="CRITICAL",
                        profile=current_profile,
                        line=ln,
                        message=f"Write access to system configuration '{path} {perms},' risks host takeover.",
                        remediation="Allow only read-only ('r') access to required /etc files.",
                    )
                )
            elif _is_shadow_path(path) and ("r" in perms or has_write):
                findings.append(
                    Finding(
                        rule_id="AA-003",
                        severity="CRITICAL",
                        profile=current_profile,
                        line=ln,
                        message=f"Sensitive credential file access '{path} {perms},'.",
                        remediation="Remove direct access to /etc/shadow; use PAM/unix_chkpwd helper.",
                    )
                )

    return findings


def run_self_test() -> int:
    # 1. Hardened profile (including path containing 'ux' and explicit deny rules -> 0 findings)
    hardened = """
    #include <tunables/global>
    profile myservice /usr/bin/myservice flags=(attach_disconnected) {
      #include <abstractions/base>
      capability net_bind_service,
      deny capability sys_admin,
      deny network raw,
      network inet stream,
      /usr/bin/tmux ix,
      /etc/myservice/config.yaml r,
      /var/lib/myservice/** rw,
      # capability sys_ptrace,
    }
    """
    assert audit_apparmor(hardened) == [], f"Unexpected findings: {audit_apparmor(hardened)}"

    # 2. Vulnerable profile triggering all rules AA-001..AA-006
    vuln = """
    profile /usr/bin/risky flags=(complain) {
      capability sys_admin,
      network raw,
      mount,
      /** rwk,
      /etc/shadow r,
      /usr/bin/helper Ux,
    }
    """
    ids = {f.rule_id for f in audit_apparmor(vuln)}
    assert {"AA-001", "AA-002", "AA-003", "AA-004", "AA-005", "AA-006"}.issubset(ids), ids

    # 3. V3 Adversarial tests: named profile w/ attachment, multi-cap, nested subprofile stack, shadow glob
    adv = """
    profile parent_svc /usr/bin/parent flags=(complain) {
      profile child {
        /tmp/foo r,
      }
      capability net_bind_service sys_admin,
      /etc/shadow* r,
    }
    """
    f_adv = audit_apparmor(adv)
    ids_adv = {f.rule_id for f in f_adv}
    assert {"AA-001", "AA-002", "AA-003"}.issubset(ids_adv), ids_adv
    assert all(f.profile == "parent_svc" for f in f_adv), f_adv

    print("SELF-TEST PASSED: 3/3 AppArmor MAC confinement audit suites verified (V3 hardened).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Linux AppArmor MAC profiles")
    parser.add_argument("profile", nargs="?", type=Path, help="Path to AppArmor profile")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.profile:
        parser.error("Provide a path to an AppArmor profile or --self-test")

    findings = audit_apparmor(args.profile.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"total": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        if not findings:
            print("OK: 0 findings.")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.profile}:{f.line}) {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
