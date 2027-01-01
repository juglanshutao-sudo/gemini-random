#!/usr/bin/env python3
"""Flarum (config.php) Forum Security Auditor."""
import json, re, sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_PASSWORDS = {"", "root", "password", "flarum", "123456", "admin", "changeme", "secret"}

def _strip_php_comments(text: str) -> str:
    out = []
    i, n = 0, len(text)
    in_str = None
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
        else:
            if ch in ("'", '"'):
                in_str = ch
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                end = text.find("*/", i + 2)
                i = n if end == -1 else end + 2
            elif (ch == "/" and i + 1 < n and text[i + 1] == "/") or ch == "#":
                nl = text.find("\n", i)
                i = n if nl == -1 else nl
            else:
                out.append(ch)
                i += 1
    return "".join(out)

def _extract_php_array_block(text: str, key: str):
    m = re.search(rf"""['"]{re.escape(key)}['"]\s*=>\s*\[""", text)
    if not m:
        return None
    start = m.end()
    depth = 1
    i, n = start, len(text)
    in_str = None
    while i < n and depth > 0:
        ch = text[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_str:
                in_str = None
        else:
            if ch in ("'", '"'):
                in_str = ch
            elif ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    return text[start:i]
        i += 1
    return None

def _extract_php_scalar(text: str, key: str):
    m = re.search(rf"""['"]{re.escape(key)}['"]\s*=>\s*(true|false|null|'[^']*'|"[^"]*"|\d+)""", text, re.IGNORECASE)
    if not m:
        return None
    raw = m.group(1).strip()
    low = raw.lower()
    if low == "true": return True
    if low == "false": return False
    if low == "null": return None
    if (raw.startswith("'") and raw.endswith("'")) or (raw.startswith('"') and raw.endswith('"')):
        return raw[1:-1]
    return int(raw) if raw.isdigit() else raw

def audit_flarum_config(text: str) -> dict:
    clean = _strip_php_comments(text)
    findings = []
    def add(rule_id, sev, msg, fix):
        findings.append({"id": rule_id, "severity": sev, "message": msg, "remediation": fix})

    # FL-001: Debug mode enabled in production
    if _extract_php_scalar(clean, "debug") is True:
        add("FL-001", "CRITICAL", "'debug' => true exposes stack traces, SQL queries, and internal paths to public users.", "Set 'debug' => false in production config.php.")

    # FL-002: Non-HTTPS site URL (exact hostname check)
    url = _extract_php_scalar(clean, "url")
    if isinstance(url, str):
        pu = urlparse(url)
        if pu.scheme.lower() == "http" and (pu.hostname or "").lower() not in {"localhost", "127.0.0.1", "::1"}:
            add("FL-002", "HIGH", f"Forum 'url' ({url}) uses cleartext HTTP instead of HTTPS.", "Serve Flarum over HTTPS and update 'url' to https://...")

    # FL-003/004/005: Database credentials & host exposure (balanced bracket scan)
    db_txt = _extract_php_array_block(clean, "database")
    if db_txt is not None:
        db_driver = str(_extract_php_scalar(db_txt, "driver") or "mysql").lower()
        db_user = _extract_php_scalar(db_txt, "username")
        db_pass = _extract_php_scalar(db_txt, "password")
        db_host = _extract_php_scalar(db_txt, "host")
        pass_from_env = bool(re.search(r"""['"]password['"]\s*=>\s*(?:getenv\s*\(|\$_ENV|\$_SERVER)""", db_txt))
        if isinstance(db_user, str) and db_user.lower() == "root":
            add("FL-003", "HIGH", "Database connects as privileged 'root' user.", "Create a least-privilege dedicated MySQL/MariaDB user scoped to the Flarum schema.")
        if db_driver != "sqlite" and not pass_from_env:
            if db_pass is None or (isinstance(db_pass, str) and (len(db_pass) < 12 or db_pass.lower() in WEAK_PASSWORDS)):
                add("FL-004", "CRITICAL", "Database password is empty, default, or shorter than 12 characters.", "Use a >=16-char high-entropy password loaded from environment or protected secrets.")
        has_nonempty_opts = bool(re.search(r"""['"]options['"]\s*=>\s*\[\s*[^\]\s]""", db_txt))
        if db_driver != "sqlite" and isinstance(db_host, str) and db_host not in ("localhost", "127.0.0.1", "::1") and not has_nonempty_opts:
            add("FL-005", "MEDIUM", f"Remote database host '{db_host}' configured without explicit PDO SSL options.", "Configure PDO::MYSQL_ATTR_SSL_CA / TLS verification for remote DB connections.")

    # FL-006: X-Powered-By header disclosure
    if _extract_php_scalar(clean, "poweredByHeader") is True:
        add("FL-006", "LOW", "'poweredByHeader' => true advertises Flarum version/fingerprint in HTTP responses.", "Set 'poweredByHeader' => false under 'headers'.")

    # FL-007: Weak or missing Referrer-Policy
    ref_pol = _extract_php_scalar(clean, "referrerPolicy")
    if ref_pol is None or str(ref_pol).lower() in ("unsafe-url", "no-referrer-when-downgrade", ""):
        add("FL-007", "MEDIUM", f"Weak or missing 'referrerPolicy' ({ref_pol!r}) may leak private thread URLs or tokens.", "Set 'referrerPolicy' => 'strict-origin-when-cross-origin' or 'same-origin'.")

    # FL-008: Strict SQL mode disabled
    if _extract_php_scalar(clean, "strict") is False:
        add("FL-008", "LOW", "Database 'strict' => false allows silent truncation and type coercion.", "Enable 'strict' => true in the database array.")

    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}

def _self_test():
    insecure = """<?php return [
      'debug' => true,
      'database' => [
        'driver' => 'mysql',
        'host' => '10.0.1.20',
        'options' => [],
        'username' => 'root',
        'password' => 'flarum',
        'strict' => false,
      ],
      'url' => 'http://localhost.attacker.org',
      'headers' => [
        'poweredByHeader' => true,
        'referrerPolicy' => 'unsafe-url',
      ],
    ];"""
    r1 = audit_flarum_config(insecure)
    ids1 = {f["id"] for f in r1["findings"]}
    assert ids1 == {"FL-001", "FL-002", "FL-003", "FL-004", "FL-005", "FL-006", "FL-007", "FL-008"}, ids1

    hardened = """<?php return [
      // 'debug' => true,
      'debug' => false,
      'database' => [
        'driver' => 'mysql',
        'host' => '10.0.1.20',
        'options' => [PDO::MYSQL_ATTR_SSL_CA => '/etc/ssl/ca.pem'],
        'username' => 'flarum_app',
        'password' => getenv('FLARUM_DB_PASS'),
        'strict' => true,
      ],
      'url' => 'https://forum.example.org',
      'headers' => [
        'poweredByHeader' => false,
        'referrerPolicy' => 'strict-origin-when-cross-origin',
      ],
    ];"""
    r2 = audit_flarum_config(hardened)
    assert r2["total_findings"] == 0 and r2["score"] == 100, r2
    print(f"FLARUM_SELFTEST_PASS insecure_score={r1['score']} findings={r1['total_findings']} hardened_score={r2['score']}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        _self_test()
    elif len(sys.argv) > 1:
        print(json.dumps(audit_flarum_config(Path(sys.argv[1]).read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
    else:
        _self_test()
