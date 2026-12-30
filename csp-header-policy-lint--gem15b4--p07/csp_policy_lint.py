#!/usr/bin/env python3
"""Zero-dependency Content-Security-Policy (CSP3) Header Policy Auditor (P07).

Audits CSP header strings against W3C CSP3 & OWASP CSP Cheat Sheet:
CSP-001: 'unsafe-inline' in script-src / script-src-elem / script-src-attr / default-src (without valid nonce/hash)
CSP-002: 'unsafe-eval' or 'wasm-unsafe-eval' permitting dynamic code execution
CSP-003: Wildcard '*', wildcard subdomains ('*.domain', 'https://*'), or broad schemes ('http:', 'data:', 'javascript:', 'filesystem:')
CSP-004: Missing object-src 'none' (Flash/plugin XSS vector)
CSP-005: Missing or overly broad base-uri restriction (base-tag hijacking)
CSP-006: Missing or wildcard frame-ancestors (clickjacking protection)
CSP-007: Duplicate directive declarations (browsers ignore subsequent duplicates)
CSP-008: Report-Only header (non-enforcing policy)
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

BROAD_SCHEMES = {"*", "http:", "https:", "data:", "blob:", "javascript:", "filesystem:"}
VALID_HASH_RE = re.compile(r"^'sha(256|384|512)-[a-z0-9+/=_-]{16,}'$", re.I)
VALID_NONCE_RE = re.compile(r"^'nonce-[a-z0-9+/=_-]{8,}'$", re.I)


def parse_csp(header: str) -> tuple[dict[str, list[str]], list[str], bool]:
    directives: dict[str, list[str]] = {}
    dups: list[str] = []
    report_only = False
    text = header.strip()
    tl = text.lower()
    if tl.startswith("content-security-policy-report-only:"):
        report_only = True
        text = text.split(":", 1)[1].strip()
    elif tl.startswith("content-security-policy:"):
        text = text.split(":", 1)[1].strip()

    for chunk in text.split(";"):
        toks = chunk.strip().split()
        if not toks:
            continue
        name = toks[0].lower()
        vals = [t.lower() for t in toks[1:]]
        if name in directives:
            dups.append(name)
        else:
            directives[name] = vals
    return directives, dups, report_only


def _is_broad_source(tok: str) -> bool:
    if tok in BROAD_SCHEMES:
        return True
    if tok.startswith("*.") or tok.startswith("http://*") or tok.startswith("https://*"):
        return True
    return False


def audit_csp(header: str) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, directive: str, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "directive": directive, "message": msg})

    directives, dups, report_only = parse_csp(header)
    if report_only:
        add("CSP-008", "LOW", "header", "Policy uses Content-Security-Policy-Report-Only and does not enforce blocking.")

    for d in dups:
        add("CSP-007", "MEDIUM", d, f"Duplicate CSP directive '{d}'; browsers silently ignore subsequent occurrences.")

    script_targets: list[str] = [d for d in ("script-src", "script-src-elem", "script-src-attr") if d in directives]
    if not script_targets and "default-src" in directives:
        script_targets = ["default-src"]

    if not script_targets:
        add("CSP-003", "CRITICAL", "script-src", "Neither 'script-src' nor 'default-src' is defined.")
    else:
        for sdir in script_targets:
            script_vals = directives[sdir]
            has_valid_nonce_or_hash = any(
                VALID_NONCE_RE.match(v) or VALID_HASH_RE.match(v) for v in script_vals
            )
            if "'unsafe-inline'" in script_vals and not has_valid_nonce_or_hash:
                add("CSP-001", "CRITICAL", sdir, f"'{sdir}' allows 'unsafe-inline' without a valid (>=8 char) nonce or hash.")
            if "'unsafe-eval'" in script_vals or "'wasm-unsafe-eval'" in script_vals:
                tok = "'unsafe-eval'" if "'unsafe-eval'" in script_vals else "'wasm-unsafe-eval'"
                add("CSP-002", "HIGH", sdir, f"'{sdir}' permits {tok} (dynamic code execution vector).")
            bad_srcs = [v for v in script_vals if _is_broad_source(v)]
            if bad_srcs:
                add("CSP-003", "HIGH", sdir, f"'{sdir}' includes overly broad script source(s): {', '.join(bad_srcs)}.")

    obj_vals = directives.get("object-src", directives.get("default-src", []))
    if obj_vals != ["'none'"]:
        add("CSP-004", "HIGH", "object-src", "Missing explicit \"object-src 'none'\" to block plugin/object injection.")

    if "base-uri" not in directives:
        add("CSP-005", "MEDIUM", "base-uri", "Missing 'base-uri' directive; attackers can inject <base> tags to hijack relative scripts.")
    elif any(_is_broad_source(v) for v in directives["base-uri"]):
        add("CSP-005", "MEDIUM", "base-uri", "'base-uri' allows wildcard or broad scheme; restrict to 'self' or 'none'.")

    if "frame-ancestors" not in directives:
        add("CSP-006", "MEDIUM", "frame-ancestors", "Missing 'frame-ancestors' directive for clickjacking protection.")
    elif any(_is_broad_source(v) for v in directives["frame-ancestors"]):
        add("CSP-006", "MEDIUM", "frame-ancestors", "'frame-ancestors' allows wildcard embedding; restrict to 'none' or 'self'.")

    return findings


def self_test() -> int:
    bad = (
        "Content-Security-Policy-Report-Only: default-src 'self'; "
        "script-src-elem 'unsafe-inline' 'nonce-1' 'wasm-unsafe-eval' https://* *.cdn.example.com javascript:; "
        "base-uri *; frame-ancestors *; default-src 'none'"
    )
    f_bad = audit_csp(bad)
    rules = {x["rule"] for x in f_bad}
    assert {"CSP-001", "CSP-002", "CSP-003", "CSP-004", "CSP-005", "CSP-006", "CSP-007", "CSP-008"}.issubset(rules), f"Missing: {rules}"

    good = (
        "Content-Security-Policy: default-src 'self'; "
        "script-src 'self' 'nonce-rAnd0mVal987654'; "
        "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
    )
    f_good = audit_csp(good)
    assert len(f_good) == 0, f"Expected 0 findings, got {f_good}"
    print("csp_policy_lint self-test: 2/2 PASS (all 8 CSP3 rules caught incl. script-src-elem/short-nonce/report-only; hardened = 0)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="CSP3 Header Policy Auditor")
    ap.add_argument("policy", nargs="?", help="CSP header string or path to file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.policy:
        ap.error("Provide a CSP string/file or --self-test")
    p = Path(args.policy)
    text = p.read_text(encoding="utf-8") if p.is_file() else args.policy
    res = audit_csp(text)
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
