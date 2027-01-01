#!/usr/bin/env python3
"""BunkerWeb Self-Hosted WAF .env Security Auditor (Batch 99 P10)."""
import argparse
import json
import re
import sys
from pathlib import Path

ENV_PLACEHOLDER_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*(:-[^}]*)?\}$|^\$[A-Za-z_][A-Za-z0-9_]*$")

WEAK_SECRETS = {"changeme", "bunkerweb", "admin", "password", "secret", "default", "test", "123456"}

def strip_comment(line: str) -> str:
    in_sq = in_dq = False
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and (in_sq or in_dq):
            escaped = True
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "#" and not in_sq and not in_dq:
            return line[:i]
    return line

def unquote(val: str) -> str:
    v = val.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1]
    return v

def parse_env(text: str):
    env = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        cleaned = strip_comment(raw).strip()
        if not cleaned or "=" not in cleaned:
            continue
        if cleaned.startswith("export "):
            cleaned = cleaned[7:].strip()
        k, v = cleaned.split("=", 1)
        env[k.strip().upper()] = (lineno, unquote(v))
    return env

def is_no(env, key: str) -> bool:
    return key in env and env[key][1].lower() in {"no", "false", "0", "off"}

def is_yes(env, key: str) -> bool:
    return key in env and env[key][1].lower() in {"yes", "true", "1", "on"}

def audit_text(text: str):
    findings = []
    env = parse_env(text)

    def add(rule_id, severity, line, message, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "line": line,
            "message": message, "remediation": remediation,
        })

    # BNK-001: TLS disabled or HTTP->HTTPS redirect disabled
    if is_no(env, "AUTO_LETS_ENCRYPT") and is_no(env, "GENERATE_SELF_SIGNED_SSL") and not is_yes(env, "USE_CUSTOM_SSL"):
        add("BNK-001", "CRITICAL", env["AUTO_LETS_ENCRYPT"][0],
            "All TLS certificate modes (`AUTO_LETS_ENCRYPT`, `GENERATE_SELF_SIGNED_SSL`, `USE_CUSTOM_SSL`) are disabled.",
            "Enable `AUTO_LETS_ENCRYPT=yes` or `USE_CUSTOM_SSL=yes`.")
    if is_no(env, "REDIRECT_HTTP_TO_HTTPS"):
        add("BNK-001", "CRITICAL", env["REDIRECT_HTTP_TO_HTTPS"][0],
            "`REDIRECT_HTTP_TO_HTTPS=no` allows plaintext HTTP traffic without automatic HTTPS upgrade.",
            "Set `REDIRECT_HTTP_TO_HTTPS=yes`.")

    # BNK-002: ModSecurity or OWASP CRS disabled
    if is_no(env, "USE_MODSECURITY"):
        add("BNK-002", "CRITICAL", env["USE_MODSECURITY"][0],
            "`USE_MODSECURITY=no` disables BunkerWeb's core ModSecurity WAF engine.",
            "Set `USE_MODSECURITY=yes`.")
    if is_no(env, "USE_MODSECURITY_CRS"):
        add("BNK-002", "CRITICAL", env["USE_MODSECURITY_CRS"][0],
            "`USE_MODSECURITY_CRS=no` disables the OWASP Core Rule Set.",
            "Set `USE_MODSECURITY_CRS=yes`.")

    # BNK-003: Rate limiting or Bad Behavior ban disabled
    if is_no(env, "USE_LIMIT_REQ"):
        add("BNK-003", "HIGH", env["USE_LIMIT_REQ"][0],
            "`USE_LIMIT_REQ=no` disables HTTP request rate limiting.",
            "Enable `USE_LIMIT_REQ=yes` and tune `LIMIT_REQ_RATE`.")
    if is_no(env, "USE_BAD_BEHAVIOR"):
        add("BNK-003", "HIGH", env["USE_BAD_BEHAVIOR"][0],
            "`USE_BAD_BEHAVIOR=no` disables automatic banning of repeat offenders.",
            "Set `USE_BAD_BEHAVIOR=yes`.")

    # BNK-004: Weak admin password / API token or unguarded API
    for skey in ("UI_ADMIN_PASSWORD", "API_TOKEN"):
        if skey in env:
            ln, val = env[skey]
            if not ENV_PLACEHOLDER_RE.match(val.strip()) and (len(val) < 12 or val.lower() in WEAK_SECRETS):
                add("BNK-004", "HIGH", ln,
                    f"`{skey}` is weak or shorter than 12 characters.",
                    f"Use a high-entropy random secret (>= 24 chars) for `{skey}`.")
    if is_yes(env, "USE_API") and not env.get("API_WHITELIST_IP", (0, ""))[1].strip():
        add("BNK-004", "HIGH", env["USE_API"][0],
            "`USE_API=yes` without `API_WHITELIST_IP` exposes the BunkerWeb control API.",
            "Restrict `API_WHITELIST_IP` to trusted management CIDRs and enforce `API_TOKEN`.")

    # BNK-005: Dangerous HTTP methods or directory listing
    if "ALLOWED_METHODS" in env:
        ln, methods = env["ALLOWED_METHODS"]
        parts = {m.strip().upper() for m in re.split(r"[|,\s]+", methods) if m.strip()}
        risky = parts & {"TRACE", "TRACK", "CONNECT"}
        if risky:
            add("BNK-005", "HIGH", ln,
                f"`ALLOWED_METHODS` permits risky HTTP method(s): {sorted(risky)}.",
                "Restrict `ALLOWED_METHODS` to `GET|POST|HEAD` (or minimal required REST verbs).")
    if is_yes(env, "AUTOINDEX"):
        add("BNK-005", "HIGH", env["AUTOINDEX"][0],
            "`AUTOINDEX=yes` enables directory listing on served paths.",
            "Set `AUTOINDEX=no`.")

    # BNK-006: Security headers stripped
    if "X_FRAME_OPTIONS" in env and env["X_FRAME_OPTIONS"][1].strip() == "":
        add("BNK-006", "MEDIUM", env["X_FRAME_OPTIONS"][0],
            "`X_FRAME_OPTIONS` is explicitly emptied, weakening clickjacking protection.",
            "Set `X_FRAME_OPTIONS=DENY` or `SAMEORIGIN`.")
    if "STRICT_TRANSPORT_SECURITY" in env and env["STRICT_TRANSPORT_SECURITY"][1].strip() == "":
        add("BNK-006", "MEDIUM", env["STRICT_TRANSPORT_SECURITY"][0],
            "`STRICT_TRANSPORT_SECURITY` (HSTS) is explicitly emptied.",
            "Set `STRICT_TRANSPORT_SECURITY=max-age=31536000; includeSubDomains`.")

    return findings

def run_self_test():
    insecure = """
AUTO_LETS_ENCRYPT=no
GENERATE_SELF_SIGNED_SSL=no
USE_CUSTOM_SSL=no
REDIRECT_HTTP_TO_HTTPS=no
USE_MODSECURITY=no
USE_MODSECURITY_CRS=no
USE_LIMIT_REQ=no
USE_BAD_BEHAVIOR=no
USE_API=yes
API_TOKEN=bunkerweb
UI_ADMIN_PASSWORD=changeme
ALLOWED_METHODS=GET|POST|TRACE
AUTOINDEX=yes
X_FRAME_OPTIONS=""
STRICT_TRANSPORT_SECURITY=""
"""
    f_bad = audit_text(insecure)
    ids = {f["rule_id"] for f in f_bad}
    assert {"BNK-001", "BNK-002", "BNK-003", "BNK-004", "BNK-005", "BNK-006"}.issubset(ids), f"Missing: {ids}"

    secure = """
AUTO_LETS_ENCRYPT=yes
REDIRECT_HTTP_TO_HTTPS=yes
USE_MODSECURITY=yes
USE_MODSECURITY_CRS=yes
USE_LIMIT_REQ=yes
USE_BAD_BEHAVIOR=yes
USE_API=yes
API_WHITELIST_IP=10.0.0.0/24
API_TOKEN="${BW_API_TOKEN}"
UI_ADMIN_PASSWORD="${BW_ADMIN_PASS}"
ALLOWED_METHODS="GET|POST|HEAD" # comment with TRACE
AUTOINDEX=no
X_FRAME_OPTIONS="DENY"
STRICT_TRANSPORT_SECURITY="max-age=31536000; includeSubDomains"
"""
    f_good = audit_text(secure)
    assert len(f_good) == 0, f"Expected 0 findings, got: {f_good}"
    print(f"BUNKERWEB_SELF_TEST_PASS: insecure_findings={len(f_bad)}, secure_findings={len(f_good)}")

def main():
    ap = argparse.ArgumentParser(description="BunkerWeb WAF .env Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fail-on", choices=["CRITICAL", "HIGH", "MEDIUM"], default="HIGH")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.path:
        ap.error("Provide a .env path or --self-test")
    findings = audit_text(Path(args.path).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"file": args.path, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
        if not findings:
            print("PASS: 0 security findings.")
    order = {"MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}
    return 1 if any(order[f["severity"]] >= order[args.fail_on] for f in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
