#!/usr/bin/env python3
"""EnvGuard CLI (Batch 2 P05 - Real-Demand C-Class Tool)
Audits .env files against .env.example for missing/extra/empty/placeholder keys
and detects high-entropy or pattern-matched secret leaks. Outputs JSON or Markdown.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Dict, List, Tuple


SECRET_PATTERNS = [
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub PAT", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    ("OpenAI / Stripe Secret", re.compile(r"\b(?:sk|rk)_(?:live|test|proj)_[A-Za-z0-9_-]{16,}\b")),
    ("Generic Private Key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Slack Token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{16,}\b")),
]

PLACEHOLDER_RE = re.compile(r"^(?:changeme|your[_-]?.*|replace[_-]?me|example|todo|xxx+|placeholder)$", re.I)
SENSITIVE_KEY_RE = re.compile(r"(?:SECRET|TOKEN|KEY|PASSWORD|PASSWD|PWD|PRIVATE|CREDENTIAL|AUTH)", re.I)
NON_SECRET_SUFFIX_RE = re.compile(r"(?:_URL|_URI|_HOST|_PORT|_HEADER|_ENABLED|_MODE|_REGION|_NAME|_EMAIL)$", re.I)
PLAIN_URL_RE = re.compile(r"^https?://[^@/\s]+(?:/[^\s?]*)?$", re.I)


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: Dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def _strip_unquoted_comment(val: str) -> str:
    in_single = False
    in_double = False
    for idx, ch in enumerate(val):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double and (idx == 0 or val[idx - 1].isspace()):
            return val[:idx].strip()
    return val.strip()


def parse_env(text: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        k, v = line.split("=", 1)
        k = k.strip()
        v = _strip_unquoted_comment(v.strip())
        if len(v) >= 2 and ((v[0] == v[-1] == '"') or (v[0] == v[-1] == "'")):
            v = v[1:-1]
        out[k] = v
    return out


def audit_env(example_text: str, target_text: str, fail_on_placeholder: bool = False) -> Dict[str, object]:
    ex = parse_env(example_text)
    tg = parse_env(target_text)
    missing = sorted(k for k in ex if k not in tg)
    extra = sorted(k for k in tg if k not in ex)
    empty = sorted(k for k, v in tg.items() if v == "")
    placeholder_hits = sorted(k for k, v in tg.items() if v and PLACEHOLDER_RE.match(v))

    leaks: List[Dict[str, object]] = []
    for k, v in sorted(tg.items()):
        if not v or PLACEHOLDER_RE.match(v):
            continue
        matched = False
        for label, pat in SECRET_PATTERNS:
            if pat.search(v):
                leaks.append({"key": k, "reason": label, "entropy": round(shannon_entropy(v), 2)})
                matched = True
                break
        if (
            not matched
            and SENSITIVE_KEY_RE.search(k)
            and not NON_SECRET_SUFFIX_RE.search(k)
            and not PLAIN_URL_RE.match(v)
            and len(v) >= 20
        ):
            ent = shannon_entropy(v)
            if ent >= 3.8:
                leaks.append({"key": k, "reason": "High-entropy sensitive value", "entropy": round(ent, 2)})

    has_critical = bool(missing or leaks or (fail_on_placeholder and placeholder_hits))
    return {
        "status": "FAIL" if has_critical else "PASS",
        "example_keys": len(ex),
        "target_keys": len(tg),
        "missing_keys": missing,
        "extra_keys": extra,
        "empty_keys": empty,
        "placeholder_values": placeholder_hits,
        "secret_leaks": leaks,
    }


def format_markdown(report: Dict[str, object]) -> str:
    lines = [
        f"# EnvGuard Audit Report — `{report['status']}`",
        f"- Example keys: {report['example_keys']} | Target keys: {report['target_keys']}",
        f"- Missing keys ({len(report['missing_keys'])}): {', '.join(report['missing_keys']) or 'None'}",
        f"- Extra keys ({len(report['extra_keys'])}): {', '.join(report['extra_keys']) or 'None'}",
        f"- Placeholder values ({len(report['placeholder_values'])}): {', '.join(report['placeholder_values']) or 'None'}",
        f"- Secret leaks ({len(report['secret_leaks'])}):",
    ]
    for lk in report["secret_leaks"]:
        lines.append(f"  - `{lk['key']}`: {lk['reason']} (H={lk['entropy']})")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="EnvGuard CLI - .env drift & secret leak auditor")
    ap.add_argument("--example", required=True, help="Path to .env.example")
    ap.add_argument("--target", required=True, help="Path to target .env")
    ap.add_argument("--fail-on-placeholder", action="store_true", help="Fail audit if placeholder values remain")
    ap.add_argument("--format", choices=["json", "md"], default="json", help="Output format")
    args = ap.parse_args()
    rep = audit_env(
        Path(args.example).read_text(encoding="utf-8"),
        Path(args.target).read_text(encoding="utf-8"),
        fail_on_placeholder=args.fail_on_placeholder,
    )
    if args.format == "md":
        print(format_markdown(rep))
    else:
        print(json.dumps(rep, indent=2))
    raise SystemExit(0 if rep["status"] == "PASS" else 2)


if __name__ == "__main__":
    main()
