#!/usr/bin/env python3
"""Offline CIS Linux Benchmark Auditor for /etc/login.defs (Batch 29 P10)."""
import argparse, json, re, sys
from pathlib import Path

def parse_ascii_int(s: str):
    return int(s) if (s.isascii() and s.isdigit()) else None

def audit_login_defs(text: str):
    findings = []
    cfg = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        # login.defs(5): only full-line '#' comments
        if not s or s.startswith("#"):
            continue
        parts = s.split(None, 1)
        if len(parts) == 2:
            cfg[parts[0].upper()] = (parts[1].strip(), lineno)

    val, ln = cfg.get("PASS_MAX_DAYS", ("99999", 0))
    iv = parse_ascii_int(val)
    if iv is None or iv <= 0 or iv > 365:
        findings.append({"line": ln, "severity": "HIGH", "rule": "PASS_MAX_DAYS",
                         "msg": f"PASS_MAX_DAYS={val} is invalid (<= 0 or exceeds CIS maximum of 365 days)."})

    val, ln = cfg.get("PASS_MIN_DAYS", ("0", 0))
    iv = parse_ascii_int(val)
    if iv is None or iv < 1:
        findings.append({"line": ln, "severity": "MEDIUM", "rule": "PASS_MIN_DAYS",
                         "msg": f"PASS_MIN_DAYS={val} allows rapid password cycling; CIS recommends >= 1."})

    val, ln = cfg.get("PASS_WARN_AGE", ("0", 0))
    iv = parse_ascii_int(val)
    if iv is None or iv < 7:
        findings.append({"line": ln, "severity": "LOW", "rule": "PASS_WARN_AGE",
                         "msg": f"PASS_WARN_AGE={val} is below CIS minimum 7 days."})

    enc, ln = cfg.get("ENCRYPT_METHOD", ("", 0))
    if enc.upper() not in ("SHA512", "YESCRYPT"):
        sev = "CRITICAL" if enc.upper() in ("DES", "MD5", "") else "HIGH"
        findings.append({"line": ln, "severity": sev, "rule": "WEAK_ENCRYPT_METHOD",
                         "msg": f"ENCRYPT_METHOD={enc or 'unset'} is weak; use YESCRYPT or SHA512."})

    um, ln = cfg.get("UMASK", ("022", 0))
    if not re.fullmatch(r"0?[0-7]{2,3}", um):
        findings.append({"line": ln, "severity": "HIGH", "rule": "INVALID_UMASK", "msg": f"Invalid UMASK={um}."})
    else:
        mask_int = int(um, 8)
        if (mask_int & 0o027) != 0o027:
            findings.append({"line": ln, "severity": "HIGH", "rule": "PERMISSIVE_UMASK",
                             "msg": f"UMASK={um} is too permissive; CIS requires 027 or 077."})

    ret, ln = cfg.get("LOGIN_RETRIES", ("5", 0))
    iv = parse_ascii_int(ret)
    if iv is None or iv > 5 or iv < 1:
        findings.append({"line": ln, "severity": "MEDIUM", "rule": "EXCESSIVE_LOGIN_RETRIES",
                         "msg": f"LOGIN_RETRIES={ret} should be between 1 and 5."})

    return findings

def self_test():
    bad = """
PASS_MAX_DAYS   ²
PASS_MIN_DAYS   0
PASS_WARN_AGE   3
ENCRYPT_METHOD  MD5
UMASK           022
LOGIN_RETRIES   10
"""
    good = """
PASS_MAX_DAYS   90
PASS_MIN_DAYS   7
PASS_WARN_AGE   14
ENCRYPT_METHOD  YESCRYPT
UMASK           27
LOGIN_RETRIES   3
"""
    fb = audit_login_defs(bad)
    fg = audit_login_defs(good)
    assert len(fb) == 6, f"Expected 6 findings on bad (incl Unicode digit), got {fb}"
    assert len(fg) == 0, f"Expected 0 findings on hardened (incl 2-digit UMASK 27), got {fg}"
    print(f"[PASS] login_defs_auditor self-test passed ({len(fb)} findings on bad, 0 on hardened + Unicode/octal safe).")

def main():
    ap = argparse.ArgumentParser(description="Audit /etc/login.defs against CIS password & umask policy.")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    text = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
    print(json.dumps(audit_login_defs(text), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
