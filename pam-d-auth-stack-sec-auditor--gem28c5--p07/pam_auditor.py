#!/usr/bin/env python3
"""Linux /etc/pam.d/* PAM Authentication Stack Security Auditor (Batch 28 P07, V3)."""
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


def is_permissive_control(ctrl: str) -> bool:
    if ctrl in ("sufficient", "required", "requisite"):
        return True
    if ctrl.startswith("[") and re.search(r"success\s*=\s*(?:done|ok|[1-9]\d*)", ctrl):
        return True
    return False


def audit_pam(text: str) -> List[Finding]:
    findings: List[Finding] = []
    has_direct_auth = False
    has_auth_include = False
    has_faillock_preauth = False
    has_direct_pw = False
    has_pw_include = False
    has_pwquality = False

    for ln, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if "#" in s:
            s = s.split("#", 1)[0].strip()

        parts = s.split()
        if len(parts) < 3:
            continue
        ptype = parts[0].lstrip("-").lower()
        if parts[1].startswith("["):
            m_br = re.match(r"^-?\S+\s+(\[[^\]]+\])\s+(\S+)(.*)$", s)
            if not m_br:
                continue
            ctrl, mod, rest = m_br.group(1).lower(), m_br.group(2), m_br.group(3)
        else:
            ctrl, mod, rest = parts[1].lower(), parts[2], " ".join(parts[3:])

        if ctrl in ("include", "substack"):
            if ptype == "auth":
                has_auth_include = True
            elif ptype == "password":
                has_pw_include = True
            continue

        if ptype == "auth":
            has_direct_auth = True
            if ("pam_faillock.so" in mod and re.search(r"\bpreauth\b", rest)) or "pam_tally2.so" in mod:
                has_faillock_preauth = True
            if "pam_permit.so" in mod and is_permissive_control(ctrl):
                findings.append(Finding(
                    "PAM-001", "CRITICAL", ln,
                    f"auth stack uses '{ctrl} pam_permit.so', allowing passwordless authentication bypass.",
                    "Remove pam_permit.so from auth stack or replace with pam_deny.so as terminal fallback."
                ))
            if re.search(r"\b(nullok|nullok_secure)\b", rest):
                findings.append(Finding(
                    "PAM-002", "CRITICAL", ln,
                    f"Module '{mod}' enables nullok/nullok_secure, permitting login with empty passwords (CIS 5.4.1).",
                    "Remove 'nullok' and 'nullok_secure' from pam_unix.so / auth PAM directives."
                ))

        if ptype == "password":
            has_direct_pw = True
            if "pam_pwquality.so" in mod:
                has_pwquality = True
            if "pam_unix.so" in mod:
                if re.search(r"\b(md5|bigcrypt|descrypt|blowfish)\b", rest):
                    findings.append(Finding(
                        "PAM-003", "HIGH", ln,
                        f"Weak password hashing algorithm in pam_unix.so: {rest}",
                        "Use 'yescrypt' or 'sha512' with strong rounds in pam_unix.so."
                    ))
                if not re.search(r"\b(sha512|yescrypt)\b", rest):
                    findings.append(Finding(
                        "PAM-004", "MEDIUM", ln,
                        "pam_unix.so password line does not explicitly enforce sha512 or yescrypt.",
                        "Add 'yescrypt' or 'sha512' and 'remember=5' to pam_unix.so."
                    ))

        if ptype == "auth" and "pam_succeed_if.so" in mod and is_permissive_control(ctrl):
            if re.search(r"\b(uid\s*==\s*0|user\s*==\s*root)\b", rest):
                findings.append(Finding(
                    "PAM-005", "HIGH", ln,
                    f"Broad '{ctrl} pam_succeed_if.so' rule can short-circuit root authentication: {s}",
                    "Verify pam_succeed_if.so does not bypass password/MFA checks for privileged users."
                ))

    if has_direct_auth and not has_auth_include and not has_faillock_preauth:
        findings.append(Finding(
            "PAM-006", "MEDIUM", 1,
            "Auth stack lacks pam_faillock.so preauth brute-force lockout protection (CIS 5.3.2).",
            "Configure pam_faillock.so preauth/authfail with deny=5 unlock_time=900."
        ))
    if has_direct_pw and not has_pw_include and not has_pwquality:
        findings.append(Finding(
            "PAM-007", "MEDIUM", 1,
            "Password stack lacks pam_pwquality.so complexity enforcement (CIS 5.3.1).",
            "Add 'password requisite pam_pwquality.so try_first_pass retry=3 minlen=14'."
        ))
    return findings


def run_self_test() -> int:
    bad = """
auth [success=1 default=ignore] pam_permit.so
auth [success=done default=ignore] pam_succeed_if.so user == root
auth required pam_unix.so nullok_secure
password required pam_unix.so md5
"""
    good = """
auth required pam_faillock.so preauth silent deny=5 unlock_time=900
auth required pam_unix.so
auth [default=die] pam_faillock.so authfail deny=5 unlock_time=900
account sufficient pam_succeed_if.so uid < 1000 quiet
password requisite pam_pwquality.so try_first_pass retry=3 minlen=14
password required pam_unix.so yescrypt remember=5
"""
    good_inc = """
auth include common-auth
password include common-password
"""
    fb = audit_pam(bad)
    fg = audit_pam(good)
    fi = audit_pam(good_inc)
    ids = {f.rule_id for f in fb}
    assert {"PAM-001", "PAM-002", "PAM-003", "PAM-004", "PAM-005", "PAM-006", "PAM-007"}.issubset(ids), f"Missing: {ids}"
    assert len(fg) == 0 and len(fi) == 0, f"False positives: {fg} {fi}"
    print(f"[PASS] pam_auditor self-test passed ({len(fb)} findings on bad, 0 on hardened + bracketed controls & include stacks).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Linux PAM Authentication Stack Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide a PAM config path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_pam(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
