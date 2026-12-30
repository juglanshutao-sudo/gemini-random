#!/usr/bin/env python3
"""ISC BIND 9 named.conf Security Auditor (Batch 21 P10 — V3 Hardened)."""
import argparse
import json
import re
import sys
from pathlib import Path


def _strip_bind_comments(text: str) -> str:
    """Single-pass comment stripper handling //, #, and /* ... */ without cross-comment corruption."""
    out = []
    i = 0
    n = len(text)
    in_q = None
    while i < n:
        ch = text[i]
        if in_q:
            out.append(ch)
            if ch == in_q and (i == 0 or text[i - 1] != "\\"):
                in_q = None
            i += 1
        elif ch in ('"', "'"):
            in_q = ch
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            nl = text.find("\n", i)
            i = n if nl == -1 else nl
        elif ch == "#":
            nl = text.find("\n", i)
            i = n if nl == -1 else nl
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def audit_named_conf(text: str):
    clean = _strip_bind_comments(text)
    findings = []

    recursion_disabled = bool(re.search(r'\brecursion\s+no\s*;', clean, re.IGNORECASE))

    if not recursion_disabled and re.search(r'\ballow-recursion\s*\{[^}]*\b(any|0\.0\.0\.0/0)\b', clean, re.IGNORECASE):
        findings.append({"id": "BND-001", "severity": "CRITICAL", "msg": "allow-recursion { any; } turns BIND 9 into an open DNS resolver (DDoS amplification risk)."})

    if re.search(r'\ballow-transfer\s*\{[^}]*(\bany\b|0\.0\.0\.0/0)', clean, re.IGNORECASE):
        findings.append({"id": "BND-002", "severity": "CRITICAL", "msg": "allow-transfer permits any/0.0.0.0/0 AXFR zone transfers exposing internal DNS records."})

    if not re.search(r'\bversion\s+(none|"none"|""|\'\')', clean, re.IGNORECASE):
        findings.append({"id": "BND-003", "severity": "MEDIUM", "msg": "BIND version string is not hidden (set version none; to prevent CHAOS TXT fingerprinting)."})

    if not recursion_disabled:
        if re.search(r'\bdnssec-validation\s+no\s*;', clean, re.IGNORECASE) or not re.search(r'\bdnssec-validation\s+(auto|yes)\s*;', clean, re.IGNORECASE):
            findings.append({"id": "BND-004", "severity": "HIGH", "msg": "dnssec-validation is disabled or missing on recursive server (require dnssec-validation auto;)."})

    if not recursion_disabled and re.search(r'\ballow-query-cache\s*\{[^}]*\bany\b', clean, re.IGNORECASE):
        findings.append({"id": "BND-005", "severity": "HIGH", "msg": "allow-query-cache { any; } exposes DNS cache snooping to arbitrary hosts."})

    rl_m = re.search(r'\brate-limit\s*\{([^}]*)\}', clean, re.IGNORECASE)
    if not rl_m or re.search(r'\bresponses-per-second\s+0\s*;', rl_m.group(1), re.IGNORECASE):
        findings.append({"id": "BND-006", "severity": "MEDIUM", "msg": "Response Rate Limiting (rate-limit { responses-per-second > 0 }) is missing or disabled."})

    return findings


def self_test():
    bad = """
    // line comment with /* unclosed block marker
    options {
      allow-recursion { any; };
      allow-transfer { 0.0.0.0/0; };
      allow-query-cache { any; };
      dnssec-validation no;
      rate-limit { responses-per-second 0; };
    };
    """
    good = """
    /* Hardened authoritative-only BIND 9 named.conf */
    options {
      version none;
      recursion no;
      allow-transfer { none; };
      rate-limit {
        responses-per-second 10;
      };
    };
    """
    fb = audit_named_conf(bad)
    fg = audit_named_conf(good)
    assert len(fb) == 6, f"Expected 6 bad findings, got {fb}"
    assert len(fg) == 0, f"Expected 0 good findings, got {fg}"
    print(json.dumps({"self_test": "PASS", "bad": len(fb), "good": len(fg), "comment_and_auth_only": "PASS"}))


def main():
    ap = argparse.ArgumentParser(description="ISC BIND 9 named.conf security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.print_help()
        sys.exit(2)
    findings = audit_named_conf(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings": findings}, indent=2, ensure_ascii=False))
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
