#!/usr/bin/env python3
"""Deterministic PII & Secret Log Redactor CLI (Batch 5 P07 - Category C)
Zero-dependency log sanitizer detecting & redacting emails, IPv4 addresses, Luhn-verified
credit card numbers, US SSNs, AWS access keys, GitHub PATs, Bearer tokens, and JWTs,
with optional deterministic HMAC-SHA256 pseudonymization and JSON audit summary.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple


def _luhn_valid(num_str: str) -> bool:
    digits = [int(ch) for ch in num_str if ch.isdigit()]
    if not (13 <= len(digits) <= 19):
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("AWS_ACCESS_KEY", re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![A-Za-z0-9])")),
    ("GITHUB_PAT", re.compile(r"(?<![A-Za-z0-9])(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}(?![A-Za-z0-9])")),
    ("JWT_TOKEN", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("BEARER_TOKEN", re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{16,}\b")),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("US_SSN", re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")),
    ("IPV4", re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\b")),
    # Structured PAN groups (4-4-4-4, 4-6-5 Amex, or contiguous 13-19 digits starting with standard card IIN 3/4/5/6)
    ("CREDIT_CARD", re.compile(r"\b(?:[3456]\d{3}[ -]\d{4}[ -]\d{4}[ -]\d{1,4}|3[47]\d{2}[ -]\d{6}[ -]\d{5}|[3456]\d{12,18})\b")),
]


def redact_text(text: str, salt: str | None = None) -> Dict:
    counts: Dict[str, int] = {}
    out = text

    def make_token(kind: str, raw: str) -> str:
        counts[kind] = counts.get(kind, 0) + 1
        if salt is not None:
            digest = hmac.new(salt.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).hexdigest()[:10]
            return f"[REDACTED:{kind}:{digest}]"
        return f"[REDACTED:{kind}]"

    for kind, pat in PATTERNS:
        if kind == "CREDIT_CARD":
            def _cc_sub(m: re.Match) -> str:
                raw = m.group(0)
                return make_token(kind, raw) if _luhn_valid(raw) else raw
            out = pat.sub(_cc_sub, out)
        else:
            out = pat.sub(lambda m, k=kind: make_token(k, m.group(0)), out)

    return {
        "redacted_text": out,
        "total_redactions": sum(counts.values()),
        "counts_by_type": counts,
    }


def main(argv: List[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Deterministic PII & Secret Log Redactor")
    p.add_argument("log_file", help="Path to log file")
    p.add_argument("--salt", default=None, help="Optional HMAC salt for deterministic pseudonymization")
    p.add_argument("--report", action="store_true", help="Output JSON report instead of raw redacted text")
    args = p.parse_args(argv)
    res = redact_text(Path(args.log_file).read_text(encoding="utf-8"), salt=args.salt)
    if args.report:
        print(json.dumps(res, indent=2))
    else:
        print(res["redacted_text"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
