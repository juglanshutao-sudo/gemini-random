#!/usr/bin/env python3
"""Offline .env / Dotenv Configuration & Secret Hygiene Auditor CLI (V3)."""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

SECRET_KEY_RE = re.compile(r"(secret|token|password|passwd|api_?key|private_?key|auth|credential)", re.I)
KNOWN_PREFIX_RE = re.compile(
    r"(A(?:KIA|SIA)[0-9A-Z]{16}|gh[pous]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,}|"
    r"glpat-[A-Za-z0-9_-]{20,}|(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}|sk-[A-Za-z0-9]{20,}|"
    r"AIza[0-9A-Za-z_-]{35}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN\s+[A-Z ]*PRIVATE KEY-----)"
)
PLACEHOLDER_RE = re.compile(r"^(changeme|example|placeholder|your_(?:key|secret|token|password)_here|xxx+|todo|<[^>]+>|\$\{.+\}|)$", re.I)
# Matches ANY scheme://user:pass@host (including https://, postgresql+psycopg2://, amqp://, mongodb+srv://, rediss://)
EMBEDDED_CRED_URL_RE = re.compile(r"^[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@", re.I)
DEBUG_TRUE_KEYS = {"DEBUG", "FLASK_DEBUG", "DJANGO_DEBUG"}


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def _strip_export(key: str) -> str:
    return re.sub(r"^export\s+", "", key).strip()


def _parse_value(v_raw: str) -> tuple[str, bool, bool]:
    """Return (unquoted_value, is_properly_quoted, has_unquoted_hazard)."""
    s = v_raw.strip()
    if not s:
        return "", True, False
    if s[0] in ("'", '"'):
        q = s[0]
        # Find closing quote respecting backslash escapes for double quotes
        i = 1
        while i < len(s):
            if q == '"' and s[i] == "\\" and i + 1 < len(s):
                i += 2
                continue
            if s[i] == q:
                trailing = s[i + 1 :].strip()
                # Allow trailing inline comment after closing quote
                if not trailing or trailing.startswith("#"):
                    return s[1:i], True, False
                return s[1:i], False, True
            i += 1
        return s[1:], False, True
    has_hazard = (" " in s or "\t" in s or "#" in s)
    return s, False, has_hazard


def parse_dotenv_keys(text: str) -> set[str]:
    keys: set[str] = set()
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k = _strip_export(line.split("=", 1)[0].strip())
        if k:
            keys.add(k)
    return keys


def audit_dotenv(text: str, example_text: str | None = None) -> list[dict]:
    findings: list[dict] = []
    seen: dict[str, int] = {}

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            findings.append({"rule": "ENV003", "severity": "MEDIUM", "line": lineno, "key": "-", "msg": "Malformed line without '=' separator."})
            continue
        k_part, v_part = line.split("=", 1)
        key = _strip_export(k_part.strip())
        val, _, has_hazard = _parse_value(v_part)

        if key in seen:
            findings.append({"rule": "ENV002", "severity": "HIGH", "line": lineno, "key": key, "msg": f"Duplicate key '{key}' (previously defined on line {seen[key]}) silently overrides earlier value."})
        seen[key] = lineno

        if has_hazard:
            findings.append({"rule": "ENV003", "severity": "MEDIUM", "line": lineno, "key": key, "msg": f"Unquoted value for '{key}' contains spaces or '#' (parser-dependent truncation hazard)."})

        if KNOWN_PREFIX_RE.search(val):
            findings.append({"rule": "ENV001", "severity": "CRITICAL", "line": lineno, "key": key, "msg": f"Known credential/key pattern detected in '{key}'."})
        elif SECRET_KEY_RE.search(key) and len(val) >= 12 and not PLACEHOLDER_RE.match(val) and shannon_entropy(val) >= 3.4:
            findings.append({"rule": "ENV001", "severity": "HIGH", "line": lineno, "key": key, "msg": f"High-entropy secret ({shannon_entropy(val):.2f} bits/char) committed in '{key}'."})

        ku = key.upper()
        if (ku in DEBUG_TRUE_KEYS and val.lower() in ("1", "true", "yes")) or (ku in ("NODE_ENV", "RAILS_ENV") and val.lower() == "development") or (ku == "NODE_TLS_REJECT_UNAUTHORIZED" and val == "0"):
            findings.append({"rule": "ENV004", "severity": "MEDIUM", "line": lineno, "key": key, "msg": f"Unsafe dev/debug/TLS-bypass flag '{key}={val}'."})

        if EMBEDDED_CRED_URL_RE.match(val):
            findings.append({"rule": "ENV005", "severity": "HIGH", "line": lineno, "key": key, "msg": f"Connection URI in '{key}' embeds plaintext credentials."})

    if example_text is not None:
        required = parse_dotenv_keys(example_text)
        for mk in sorted(required - set(seen.keys())):
            findings.append({"rule": "ENV006", "severity": "MEDIUM", "line": 0, "key": mk, "msg": f"Required key '{mk}' from template is missing."})

    return findings


def self_test() -> int:
    bad = """
export\tAPI_SECRET=YOUR_ACTUAL_SECRET_KEY_1234567890
AWS_KEY=AKIAIOSFODNN7EXAMPLE
DATABASE_URL=postgresql+psycopg2://admin:supersecret@db.internal:5432/prod
MQ_URL=amqp://guest:guest@mq.internal:5672/
DEBUG=true
GREETING=hello world # unquoted
DEBUG=false
"""
    tpl = "AWS_KEY=\nREQUIRED_SERVICE_URL=\n"
    good = """
NODE_ENV=production
APP_PORT=8080
API_SECRET="changeme" # inline comment after closing quote
GREETING="hello world"
"""
    r_bad = {f["rule"] for f in audit_dotenv(bad, example_text=tpl)}
    r_good = audit_dotenv(good)
    assert {"ENV001", "ENV002", "ENV003", "ENV004", "ENV005", "ENV006"}.issubset(r_bad), f"Missing rules: {r_bad}"
    assert len(r_good) == 0, f"Unexpected findings on clean .env with trailing comment: {r_good}"
    print("dotenv_guard self-test: 2/2 PASS (including scheme://user:pass@, export\\t, YOUR_ACTUAL bypass, quote+comment non-FP)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline .env Secret & Hygiene Auditor")
    ap.add_argument("env_file", nargs="?", help="Path to .env file")
    ap.add_argument("--example", help="Optional .env.example template to check missing keys")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.env_file:
        ap.print_help()
        return 2
    try:
        text = Path(args.env_file).read_text(encoding="utf-8")
        tpl = Path(args.example).read_text(encoding="utf-8") if args.example else None
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    findings = audit_dotenv(text, example_text=tpl)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} (L{f['line']} {f['key']}): {f['msg']}")
        if not findings:
            print("OK: 0 findings.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
