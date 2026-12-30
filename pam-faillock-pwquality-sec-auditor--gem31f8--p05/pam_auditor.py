#!/usr/bin/env python3
"""Linux PAM pwquality.conf & faillock.conf CIS 5.4 Security Auditor.

Audits /etc/security/pwquality.conf and /etc/security/faillock.conf against
CIS Linux Benchmark 5.4 hardening controls with escape-aware inline comment
stripping, last-wins directive semantics, credit-based complexity equivalence,
and adversarial bypass tests.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    file_type: str
    directive: str
    line: int
    message: str
    remediation: str


def strip_inline_comment(raw_line: str) -> str:
    """Strip '#' comments while preserving quoted strings and escaped quotes."""
    in_single = False
    in_double = False
    escaped = False
    out: List[str] = []
    for ch in raw_line:
        if escaped:
            out.append(ch)
            escaped = False
            continue
        if ch == "\\" and (in_single or in_double):
            out.append(ch)
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            break
        out.append(ch)
    return "".join(out).strip()


def _unquote(val: str) -> str:
    v = val.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
        return v[1:-1].strip()
    return v


def parse_pam_conf(text: str) -> Tuple[Dict[str, Tuple[Optional[str], int]], List[Tuple[int, str]]]:
    """Parse PAM key=value or flag-only config with last-wins semantics."""
    directives: Dict[str, Tuple[Optional[str], int]] = {}
    parse_errors: List[Tuple[int, str]] = []
    for idx, raw in enumerate(text.splitlines(), start=1):
        line = strip_inline_comment(raw)
        if not line:
            continue
        if "=" in line:
            key_part, val_part = line.split("=", 1)
            key = key_part.strip().lower()
            val = _unquote(val_part)
            if not key or any(c.isspace() for c in key):
                parse_errors.append((idx, raw))
                continue
            directives[key] = (val, idx)
        else:
            parts = line.split()
            if len(parts) == 1:
                directives[parts[0].lower()] = (None, idx)
            elif len(parts) == 2:
                directives[parts[0].lower()] = (_unquote(parts[1]), idx)
            else:
                parse_errors.append((idx, raw))
    return directives, parse_errors


def _parse_int(val: Optional[str]) -> Optional[int]:
    if val is None:
        return None
    try:
        return int(val, 10)
    except ValueError:
        return None


def _is_flag_enabled(dirs: Dict[str, Tuple[Optional[str], int]], key: str) -> bool:
    """Return True if a PAM boolean flag is present and not explicitly set to 0/false/off."""
    if key not in dirs:
        return False
    val, _ = dirs[key]
    if val is None:
        return True
    low = val.strip().lower()
    if low in ("0", "false", "no", "off"):
        return False
    if low in ("1", "true", "yes", "on"):
        return True
    n = _parse_int(val)
    return n is not None and n > 0


def audit_pwquality(text: str) -> List[Finding]:
    """Audit /etc/security/pwquality.conf text against CIS 5.4.1."""
    findings: List[Finding] = []
    dirs, errors = parse_pam_conf(text)

    for line_no, raw in errors:
        findings.append(
            Finding(
                rule_id="PAM-PWQ-000",
                severity="MEDIUM",
                file_type="pwquality.conf",
                directive="syntax",
                line=line_no,
                message=f"Malformed configuration line: {raw.strip()}",
                remediation="Use valid 'key = value' or standalone flag syntax.",
            )
        )

    # 1. minlen >= 14
    if "minlen" not in dirs:
        findings.append(
            Finding(
                rule_id="PAM-PWQ-001",
                severity="HIGH",
                file_type="pwquality.conf",
                directive="minlen",
                line=0,
                message="minlen is not configured (defaults to 8/9, below CIS minimum of 14).",
                remediation="Set 'minlen = 14' or higher in /etc/security/pwquality.conf.",
            )
        )
    else:
        val, ln = dirs["minlen"]
        n = _parse_int(val)
        if n is None or n < 14:
            findings.append(
                Finding(
                    rule_id="PAM-PWQ-001",
                    severity="HIGH",
                    file_type="pwquality.conf",
                    directive="minlen",
                    line=ln,
                    message=f"minlen is set to '{val}' (must be an integer >= 14).",
                    remediation="Set 'minlen = 14' or higher.",
                )
            )

    # 2. minclass >= 3 OR at least 3 character credits <= -1
    credit_keys = ("dcredit", "ucredit", "lcredit", "ocredit")
    strict_credits = 0
    for ck in credit_keys:
        if ck in dirs:
            cv = _parse_int(dirs[ck][0])
            if cv is not None and cv <= -1:
                strict_credits += 1

    if strict_credits < 3:
        if "minclass" not in dirs:
            findings.append(
                Finding(
                    rule_id="PAM-PWQ-002",
                    severity="MEDIUM",
                    file_type="pwquality.conf",
                    directive="minclass",
                    line=0,
                    message="Neither minclass >= 3 nor at least 3 character credits (dcredit/ucredit/lcredit/ocredit <= -1) are configured.",
                    remediation="Set 'minclass = 4' (or at least 3) or require character classes with negative credits.",
                )
            )
        else:
            val, ln = dirs["minclass"]
            n = _parse_int(val)
            if n is None or n < 3:
                findings.append(
                    Finding(
                        rule_id="PAM-PWQ-002",
                        severity="MEDIUM",
                        file_type="pwquality.conf",
                        directive="minclass",
                        line=ln,
                        message=f"minclass is set to '{val}' (below recommended minimum of 3).",
                        remediation="Set 'minclass = 3' or 'minclass = 4'.",
                    )
                )

    # 3. difok >= 2
    if "difok" not in dirs:
        findings.append(
            Finding(
                rule_id="PAM-PWQ-003",
                severity="MEDIUM",
                file_type="pwquality.conf",
                directive="difok",
                line=0,
                message="difok is not explicitly set (should require >= 2 characters changed from old password).",
                remediation="Set 'difok = 2' (or higher, e.g. 4).",
            )
        )
    else:
        val, ln = dirs["difok"]
        n = _parse_int(val)
        if n is None or n < 2:
            findings.append(
                Finding(
                    rule_id="PAM-PWQ-003",
                    severity="MEDIUM",
                    file_type="pwquality.conf",
                    directive="difok",
                    line=ln,
                    message=f"difok is set to '{val}' (must be >= 2).",
                    remediation="Set 'difok = 2' or higher.",
                )
            )

    # 4. maxrepeat (1..3 recommended; 0 disables check)
    if "maxrepeat" in dirs:
        val, ln = dirs["maxrepeat"]
        n = _parse_int(val)
        if n is None or n <= 0 or n > 3:
            findings.append(
                Finding(
                    rule_id="PAM-PWQ-004",
                    severity="LOW",
                    file_type="pwquality.conf",
                    directive="maxrepeat",
                    line=ln,
                    message=f"maxrepeat is set to '{val}' (0 disables consecutive repeat checks; >3 is overly permissive).",
                    remediation="Set 'maxrepeat = 3' or lower (non-zero).",
                )
            )

    # 5. dictcheck must be positive integer (1) if specified
    if "dictcheck" in dirs:
        val, ln = dirs["dictcheck"]
        n = _parse_int(val)
        if n is None or n <= 0:
            findings.append(
                Finding(
                    rule_id="PAM-PWQ-005",
                    severity="HIGH",
                    file_type="pwquality.conf",
                    directive="dictcheck",
                    line=ln,
                    message=f"dictcheck is set to '{val}' (disables or invalidates dictionary word rejection).",
                    remediation="Set 'dictcheck = 1' or remove the override.",
                )
            )

    # 6. enforcing must be positive integer (1) if specified
    if "enforcing" in dirs:
        val, ln = dirs["enforcing"]
        n = _parse_int(val)
        if n is None or n <= 0:
            findings.append(
                Finding(
                    rule_id="PAM-PWQ-006",
                    severity="HIGH",
                    file_type="pwquality.conf",
                    directive="enforcing",
                    line=ln,
                    message=f"enforcing is set to '{val}' (turns password quality checks into warnings or invalidates enforcement).",
                    remediation="Set 'enforcing = 1' to reject weak passwords.",
                )
            )

    # 7. enforce_for_root recommended
    if not _is_flag_enabled(dirs, "enforce_for_root"):
        ln = dirs["enforce_for_root"][1] if "enforce_for_root" in dirs else 0
        findings.append(
            Finding(
                rule_id="PAM-PWQ-007",
                severity="LOW",
                file_type="pwquality.conf",
                directive="enforce_for_root",
                line=ln,
                message="enforce_for_root is not enabled; root can bypass password quality rules.",
                remediation="Add 'enforce_for_root' to /etc/security/pwquality.conf.",
            )
        )

    return findings


def audit_faillock(text: str) -> List[Finding]:
    """Audit /etc/security/faillock.conf text against CIS 5.4.2."""
    findings: List[Finding] = []
    dirs, errors = parse_pam_conf(text)

    for line_no, raw in errors:
        findings.append(
            Finding(
                rule_id="PAM-FLK-000",
                severity="MEDIUM",
                file_type="faillock.conf",
                directive="syntax",
                line=line_no,
                message=f"Malformed configuration line: {raw.strip()}",
                remediation="Use valid 'key = value' or standalone flag syntax.",
            )
        )

    # 1. deny in 1..5
    if "deny" not in dirs:
        findings.append(
            Finding(
                rule_id="PAM-FLK-001",
                severity="HIGH",
                file_type="faillock.conf",
                directive="deny",
                line=0,
                message="deny is not explicitly configured in faillock.conf.",
                remediation="Set 'deny = 5' (or lower, non-zero) to lock accounts after failed attempts.",
            )
        )
    else:
        val, ln = dirs["deny"]
        n = _parse_int(val)
        if n is None or n <= 0 or n > 5:
            findings.append(
                Finding(
                    rule_id="PAM-FLK-001",
                    severity="HIGH",
                    file_type="faillock.conf",
                    directive="deny",
                    line=ln,
                    message=f"deny is set to '{val}' (0 disables lockout; >5 exceeds CIS threshold).",
                    remediation="Set 'deny = 5' or lower (1..5).",
                )
            )

    # 2. unlock_time == 0 (manual unlock) OR >= 600
    if "unlock_time" not in dirs:
        findings.append(
            Finding(
                rule_id="PAM-FLK-002",
                severity="MEDIUM",
                file_type="faillock.conf",
                directive="unlock_time",
                line=0,
                message="unlock_time is not explicitly configured.",
                remediation="Set 'unlock_time = 900' (at least 600 seconds, or 0 for manual unlock).",
            )
        )
    else:
        val, ln = dirs["unlock_time"]
        n = _parse_int(val)
        if n is None or n < 0 or (0 < n < 600):
            findings.append(
                Finding(
                    rule_id="PAM-FLK-002",
                    severity="MEDIUM",
                    file_type="faillock.conf",
                    directive="unlock_time",
                    line=ln,
                    message=f"unlock_time is set to '{val}' (must be 0 for manual unlock or >= 600 seconds).",
                    remediation="Set 'unlock_time = 900' (or 0 for admin-only unlock).",
                )
            )

    # 3. even_deny_root
    if not _is_flag_enabled(dirs, "even_deny_root"):
        ln = dirs["even_deny_root"][1] if "even_deny_root" in dirs else 0
        findings.append(
            Finding(
                rule_id="PAM-FLK-003",
                severity="MEDIUM",
                file_type="faillock.conf",
                directive="even_deny_root",
                line=ln,
                message="even_deny_root is not enabled; root account is exempt from faillock brute-force protection.",
                remediation="Add 'even_deny_root' (and optionally 'root_unlock_time = 60').",
            )
        )
    elif "root_unlock_time" in dirs:
        val, ln = dirs["root_unlock_time"]
        n = _parse_int(val)
        if n is None or (0 < n < 60) or n < 0:
            findings.append(
                Finding(
                    rule_id="PAM-FLK-004",
                    severity="LOW",
                    file_type="faillock.conf",
                    directive="root_unlock_time",
                    line=ln,
                    message=f"root_unlock_time is set to '{val}' (should be >= 60 seconds or 0).",
                    remediation="Set 'root_unlock_time = 60' or higher.",
                )
            )

    # 4. fail_interval >= 900 if explicitly lowered
    if "fail_interval" in dirs:
        val, ln = dirs["fail_interval"]
        n = _parse_int(val)
        if n is None or n < 900:
            findings.append(
                Finding(
                    rule_id="PAM-FLK-005",
                    severity="LOW",
                    file_type="faillock.conf",
                    directive="fail_interval",
                    line=ln,
                    message=f"fail_interval is set to '{val}' (< 900 seconds weakens brute-force window).",
                    remediation="Set 'fail_interval = 900' or higher.",
                )
            )

    return findings


def run_self_test() -> int:
    # 1. Hardened configs (including quoted ints) -> 0 findings
    hardened_pwq = """
    # CIS 5.4.1 hardened pwquality.conf
    minlen = "14" # inline comment with minlen = 4
    minclass = 4
    difok = 3
    maxrepeat = 3
    dictcheck = 1
    enforcing = 1
    enforce_for_root
    """
    hardened_flk = """
    # CIS 5.4.2 hardened faillock.conf
    deny = 5
    unlock_time = 900
    fail_interval = 900
    even_deny_root
    root_unlock_time = 60
    """
    assert audit_pwquality(hardened_pwq) == [], f"Unexpected pwq findings: {audit_pwquality(hardened_pwq)}"
    assert audit_faillock(hardened_flk) == [], f"Unexpected flk findings: {audit_faillock(hardened_flk)}"

    # 2. Credit-based complexity equivalence & manual unlock_time = 0
    credit_pwq = """
    minlen = 16
    dcredit = -1
    ucredit = -1
    lcredit = -1
    ocredit = -1
    difok = 2
    enforce_for_root
    """
    manual_flk = """
    deny = 3
    unlock_time = 0
    even_deny_root
    """
    assert audit_pwquality(credit_pwq) == [], f"Credit equivalence failed: {audit_pwquality(credit_pwq)}"
    assert audit_faillock(manual_flk) == [], f"Manual unlock_time=0 failed: {audit_faillock(manual_flk)}"

    # 3. Last-wins adversarial override
    override_pwq = """
    minlen = 16
    minlen = 8
    minclass = 4
    difok = 4
    dictcheck = 0
    enforcing = 0
    maxrepeat = 0
    enforce_for_root
    """
    f_pwq = audit_pwquality(override_pwq)
    ids_pwq = {f.rule_id for f in f_pwq}
    assert {"PAM-PWQ-001", "PAM-PWQ-004", "PAM-PWQ-005", "PAM-PWQ-006"}.issubset(ids_pwq), ids_pwq

    # 4. Vulnerable faillock config + explicit flag=0 bypass
    vuln_flk = """
    deny = 0
    unlock_time = 120
    fail_interval = 300
    even_deny_root = 0
    """
    f_flk = audit_faillock(vuln_flk)
    ids_flk = {f.rule_id for f in f_flk}
    assert {"PAM-FLK-001", "PAM-FLK-002", "PAM-FLK-003", "PAM-FLK-005"}.issubset(ids_flk), ids_flk

    # 5. Non-numeric adversarial values for dictcheck/enforcing and enforce_for_root=0
    bad_pwq = "minlen = fourteen\nminclass = 4\ndifok = 2\ndictcheck = off\nenforcing = -1\nenforce_for_root = 0\n"
    ids_bad = {f.rule_id for f in audit_pwquality(bad_pwq)}
    assert {"PAM-PWQ-001", "PAM-PWQ-005", "PAM-PWQ-006", "PAM-PWQ-007"}.issubset(ids_bad), ids_bad

    print("SELF-TEST PASSED: 5/5 PAM pwquality & faillock security audit suites verified (V3 hardened).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Linux PAM pwquality.conf and faillock.conf")
    parser.add_argument("--pwquality", type=Path, help="Path to pwquality.conf")
    parser.add_argument("--faillock", type=Path, help="Path to faillock.conf")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    findings: List[Finding] = []
    if args.pwquality:
        findings.extend(audit_pwquality(args.pwquality.read_text(encoding="utf-8")))
    if args.faillock:
        findings.extend(audit_faillock(args.faillock.read_text(encoding="utf-8")))

    if not args.pwquality and not args.faillock:
        parser.error("Provide --pwquality, --faillock, or --self-test")

    if args.json:
        print(json.dumps({"total": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        if not findings:
            print("OK: 0 findings.")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.file_type}:{f.line}) {f.directive}: {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
