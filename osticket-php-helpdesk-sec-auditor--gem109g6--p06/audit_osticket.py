#!/usr/bin/env python3
"""Offline security auditor for osTicket ost-config.php files."""
import argparse
import json
import re
import sys

WEAK_VALS = {"", "%config-sirnm", "changeme", "secret", "password", "osticket", "root", "admin", "123456", "default"}
LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WILDCARD_PROXIES = {"*", "0.0.0.0/0", "::/0", "0.0.0.0"}


def _strip_php_comments(code: str) -> str:
    # Remove /* ... */ block comments and // or # line comments outside quotes
    out = []
    i, n = 0, len(code)
    in_quote = None
    while i < n:
        ch = code[i]
        if in_quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(code[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
        else:
            if ch in ("'", '"'):
                in_quote = ch
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and code[i + 1] == "*":
                end = code.find("*/", i + 2)
                i = n if end == -1 else end + 2
            elif (ch == "/" and i + 1 < n and code[i + 1] == "/") or ch == "#":
                nl = code.find("\n", i)
                i = n if nl == -1 else nl
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def _extract_host(raw_host: str) -> str:
    h = raw_host.strip().lower()
    if not h:
        return ""
    if h.startswith("["):
        end = h.find("]")
        return h[1:end] if end != -1 else h
    if h.count(":") == 1:
        return h.split(":", 1)[0]
    return h


def parse_ost_config(code: str) -> dict:
    cleaned = _strip_php_comments(code)
    defines = {}
    pat = re.compile(
        r"""define\s*\(\s*['"]([A-Za-z0-9_]+)['"]\s*,\s*(?:['"]((?:\\.|[^'"\\])*)['"]|(TRUE|FALSE|\d+))\s*\)\s*;""",
        re.IGNORECASE,
    )
    for m in pat.finditer(cleaned):
        key = m.group(1)
        if m.group(2) is not None:
            val = re.sub(r"\\(.)", r"\1", m.group(2))
        else:
            val = m.group(3)
        defines[key] = val
    # Last ini_set('display_errors', ...) wins
    ini_pat = re.compile(
        r"""ini_set\s*\(\s*['"]display_errors['"]\s*,\s*['"]?([^)'"\s]+)['"]?\s*\)""",
        re.IGNORECASE,
    )
    for ini_m in ini_pat.finditer(cleaned):
        defines["INI_DISPLAY_ERRORS"] = ini_m.group(1)
    return defines


def audit_osticket_config(code: str) -> dict:
    cfg = parse_ost_config(code)
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    # OST-001: Weak or placeholder SECRET_SALT
    salt = cfg.get("SECRET_SALT", "")
    if salt.lower() in WEAK_VALS or salt.startswith("%") or len(salt) < 32:
        add("OST-001", "CRITICAL", "SECRET_SALT",
            f"SECRET_SALT is weak, template placeholder, or shorter than 32 chars (len={len(salt)}).",
            "Generate a random >=32-character SECRET_SALT during installation.")

    # OST-002: Weak DBPASS
    dbpass = cfg.get("DBPASS", "")
    if dbpass.lower() in WEAK_VALS or dbpass.startswith("%") or len(dbpass) < 12:
        add("OST-002", "CRITICAL", "DBPASS",
            "Database password is weak, placeholder, or shorter than 12 characters.",
            "Set a strong unique >=16-character database password.")

    # OST-003: Privileged DBUSER (root)
    if cfg.get("DBUSER", "").lower() in ("root", "admin", "sa"):
        add("OST-003", "HIGH", "DBUSER",
            f"Database user '{cfg.get('DBUSER')}' is overly privileged.",
            "Create a dedicated least-privilege MySQL user scoped to the osTicket database.")

    # OST-004: Remote DBHOST without TLS options (IPv6-safe)
    dbhost = _extract_host(cfg.get("DBHOST", ""))
    is_loopback = dbhost in LOOPBACK or dbhost.startswith("127.")
    if dbhost and not is_loopback and not cfg.get("DBSSLCA"):
        add("OST-004", "HIGH", "DBHOST",
            f"Remote database host '{dbhost}' configured without DBSSLCA TLS verification.",
            "Configure DBSSLCA/DBSSLCERT/DBSSLKEY for encrypted MySQL transport.")

    # OST-005: PHP display_errors enabled
    if cfg.get("INI_DISPLAY_ERRORS", "").lower() in ("1", "on", "true", "yes", "stderr", "stdout") or cfg.get("SHOW_ERRORS", "").lower() in ("1", "true", "yes", "on"):
        add("OST-005", "HIGH", "display_errors",
            "PHP error display is enabled in ost-config.php, leaking internal paths/SQL details.",
            "Disable display_errors (0) in production and log errors to server files only.")

    # OST-006: Wildcard TRUSTED_PROXIES (supports comma-separated list)
    proxy_tokens = [tok.strip() for tok in cfg.get("TRUSTED_PROXIES", "").split(",") if tok.strip()]
    if any(tok in WILDCARD_PROXIES for tok in proxy_tokens):
        add("OST-006", "HIGH", "TRUSTED_PROXIES",
            "TRUSTED_PROXIES contains a wildcard, allowing client IP spoofing via X-Forwarded-For.",
            "Restrict TRUSTED_PROXIES to exact reverse-proxy IP addresses.")

    # OST-007: OSTINSTALLED false (installer still active)
    if cfg.get("OSTINSTALLED", "TRUE").upper() != "TRUE":
        add("OST-007", "CRITICAL", "OSTINSTALLED",
            "OSTINSTALLED is not TRUE; web installer may still be exposed.",
            "Complete installation, set OSTINSTALLED to TRUE, and remove /setup directory.")

    # OST-008: Plaintext ADMIN_EMAIL default example
    if cfg.get("ADMIN_EMAIL", "").lower().endswith("@example.com"):
        add("OST-008", "LOW", "ADMIN_EMAIL",
            "ADMIN_EMAIL still uses placeholder @example.com address.",
            "Configure a real security/ops alert email for ADMIN_EMAIL.")

    sev_w = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(sev_w[f["severity"]] for f in findings))
    return {"score": score, "passed": len(findings) == 0, "finding_count": len(findings), "findings": findings}


def run_self_test():
    bad = """<?php
    DEFINE('OSTINSTALLED', FALSE);
    define('SECRET_SALT', '%CONFIG-SIRNM');
    define('DBHOST', '10.20.30.40:3306');
    define('DBUSER', 'root');
    define('DBPASS', 'osticket');
    define('TRUSTED_PROXIES', '10.0.0.1, ::/0');
    define('ADMIN_EMAIL', 'ops@example.com');
    ini_set('display_errors', '0');
    ini_set('display_errors', 'stderr');
    // define('DBSSLCA', '/etc/ssl/ca.pem');  /* commented out! */
    """
    r_bad = audit_osticket_config(bad)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {"OST-001", "OST-002", "OST-003", "OST-004", "OST-005", "OST-006", "OST-007", "OST-008"}
    assert ids == expected, f"Expected {expected}, got {ids}"

    good = """<?php
    define('OSTINSTALLED', TRUE);
    define('SECRET_SALT', '8f3kL9#pQ2xV7@mN4!wR6^tY1&zB5*cD0');
    define('DBHOST', '::1');
    define('DBUSER', 'osticket_app');
    define('DBPASS', 'Str0ng!MySQL#Pass2027');
    define('TRUSTED_PROXIES', '10.0.0.5, 10.0.0.6');
    define('ADMIN_EMAIL', 'helpdesk-sec@corp.internal');
    ini_set('display_errors', '1');
    ini_set('display_errors', '0');
    """
    r_ok = audit_osticket_config(good)
    assert r_ok["passed"] and r_ok["score"] == 100, f"Expected pass, got {r_ok}"
    print("OSTICKET AUDITOR SELF-TEST PASS (8 rules + IPv6/ini_set/case-insensitive edge cases)")


def main():
    ap = argparse.ArgumentParser(description="Audit osTicket ost-config.php for security issues.")
    ap.add_argument("file", nargs="?", help="Path to ost-config.php")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.file:
        ap.error("Provide a file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_osticket_config(fh.read())
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
