#!/usr/bin/env python3
"""Offline Lightdash .env BI Platform Security Auditor CLI."""
import argparse
import json
import re
import sys
from urllib.parse import urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres"}
WEAK_SECRETS = {"not very secret", "secret", "changeme", "lightdash", "password", "test", "default", "123456"}


def strip_value(v: str) -> str:
    """Quote-aware value unquoting and inline comment stripping."""
    v = v.strip()
    if not v:
        return ""
    if v[0] in ('"', "'"):
        q = v[0]
        m = re.match(rf"^{q}((?:\\.|[^{q}])*){q}(?:\s+#.*)?$", v)
        if m:
            return m.group(1)
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()


def is_env_placeholder(v: str) -> bool:
    return bool(re.match(r"^\$\{[A-Za-z_][A-Za-z0-9_:-]*\}$", v))


def parse_dotenv(text: str):
    env = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("export "):
            s = s[7:].strip()
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", s)
        if not m:
            continue
        k, v = m.group(1), strip_value(m.group(2))
        env[k] = (v, lineno)
    return env


def audit_lightdash(text: str):
    env = parse_dotenv(text)
    findings = []

    def add(rule_id, severity, line, message, remediation):
        findings.append({"rule_id": rule_id, "severity": severity, "line": line, "message": message, "remediation": remediation})

    # 1. LIGHTDASH_SECRET weak/default/missing
    if "LIGHTDASH_SECRET" not in env:
        add("LD-001", "CRITICAL", 1, "Missing `LIGHTDASH_SECRET` encryption key.",
            "Generate a >= 32-byte random hex secret for `LIGHTDASH_SECRET`.")
    else:
        val, ln = env["LIGHTDASH_SECRET"]
        if not is_env_placeholder(val) and (val.lower() in WEAK_SECRETS or len(val) < 32):
            add("LD-001", "CRITICAL", ln, f"Weak or default `LIGHTDASH_SECRET` (len={len(val)}).",
                "Rotate `LIGHTDASH_SECRET` to at least 32 cryptographically random characters.")

    # 2. SECURE_COOKIES disabled
    if "SECURE_COOKIES" in env:
        val, ln = env["SECURE_COOKIES"]
        if val.lower() in ("false", "0", "no"):
            add("LD-002", "HIGH", ln, "`SECURE_COOKIES=false` allows session cookies over plaintext HTTP.",
                "Set `SECURE_COOKIES=true` behind HTTPS.")
    else:
        add("LD-002", "MEDIUM", 1, "`SECURE_COOKIES` not explicitly set to `true`.",
            "Explicitly set `SECURE_COOKIES=true` in production.")

    # 3. SITE_URL plaintext HTTP or missing scheme/hostname on non-local host
    if "SITE_URL" in env:
        val, ln = env["SITE_URL"]
        try:
            u = urlparse(val)
            if not u.scheme or not u.hostname:
                add("LD-003", "MEDIUM", ln, f"Malformed or scheme-less `SITE_URL` (`{val}`).",
                    "Provide a full `https://` URL for `SITE_URL`.")
            elif u.scheme == "http" and u.hostname.lower() not in LOCAL_HOSTS:
                add("LD-003", "HIGH", ln, f"Non-local `SITE_URL` uses plaintext HTTP (`{val}`).",
                    "Use `https://` for production `SITE_URL`.")
        except ValueError:
            add("LD-003", "MEDIUM", ln, "Malformed `SITE_URL`.", "Provide a valid https:// URL.")

    # 4. Remote Postgres PGHOST without SSL
    if "PGHOST" in env:
        host, ln = env["PGHOST"]
        if host.lower() not in LOCAL_HOSTS:
            ssl_ok = False
            if "PGSSLMODE" in env and env["PGSSLMODE"][0].lower() in ("require", "verify-ca", "verify-full"):
                ssl_ok = True
            if not ssl_ok:
                add("LD-004", "HIGH", ln, f"Remote PostgreSQL host `{host}` lacks `PGSSLMODE=require/verify-full`.",
                    "Set `PGSSLMODE=verify-full` (or `require`) for remote Postgres.")

    # 5. Weak PGPASSWORD
    if "PGPASSWORD" in env:
        val, ln = env["PGPASSWORD"]
        if not is_env_placeholder(val) and (val.lower() in WEAK_SECRETS or len(val) < 12):
            add("LD-005", "HIGH", ln, "Weak or default `PGPASSWORD`.",
                "Use a strong unique password (>= 16 chars) managed by a secret store.")

    # 6. Headless browser / Chromium wildcard bind
    if "HEADLESS_BROWSER_HOST" in env:
        val, ln = env["HEADLESS_BROWSER_HOST"]
        if val in ("0.0.0.0", "::", "*", "::ffff:0.0.0.0"):
            add("LD-006", "HIGH", ln, "`HEADLESS_BROWSER_HOST` bound to wildcard address.",
                "Restrict headless browser service to internal loopback/private network.")

    # 7. SMTP plaintext / unauthenticated
    if "SMTP_SECURE" in env and env["SMTP_SECURE"][0].lower() in ("false", "0", "no"):
        add("LD-007", "MEDIUM", env["SMTP_SECURE"][1], "`SMTP_SECURE=false` disables implicit TLS for email delivery.",
            "Enable `SMTP_SECURE=true` with STARTTLS/SMTPS.")

    # 8. Open multiple-org creation
    if "ALLOW_MULTIPLE_ORGS" in env and env["ALLOW_MULTIPLE_ORGS"][0].lower() in ("true", "1", "yes"):
        add("LD-008", "MEDIUM", env["ALLOW_MULTIPLE_ORGS"][1], "`ALLOW_MULTIPLE_ORGS=true` permits arbitrary new organization creation.",
            "Set `ALLOW_MULTIPLE_ORGS=false` in single-tenant enterprise deployments.")

    score = max(0, 100 - sum({"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}.get(f["severity"], 5) for f in findings))
    return {"tool": "lightdash-env-bi-sec-auditor", "score": score, "findings_count": len(findings), "findings": findings}


def _self_test():
    bad = """
LIGHTDASH_SECRET="not very secret" # default
SECURE_COOKIES=false
SITE_URL=http://bi.corp.example.com
PGHOST=pg.corp.example.com
PGPASSWORD="changeme" # dev
HEADLESS_BROWSER_HOST=::ffff:0.0.0.0
SMTP_SECURE=no
ALLOW_MULTIPLE_ORGS=yes
"""
    good = """
LIGHTDASH_SECRET=${LIGHTDASH_SECRET_FROM_VAULT}
SECURE_COOKIES=true
SITE_URL=https://bi.corp.example.com
PGHOST=pg.corp.example.com
PGSSLMODE=verify-full
PGPASSWORD=${PG_SECRET_PASSWORD}
HEADLESS_BROWSER_HOST=127.0.0.1
SMTP_SECURE=true
ALLOW_MULTIPLE_ORGS=false
"""
    rb = audit_lightdash(bad)
    rg = audit_lightdash(good)
    ids = {f["rule_id"] for f in rb["findings"]}
    assert {"LD-001", "LD-002", "LD-003", "LD-004", "LD-005", "LD-006", "LD-007", "LD-008"}.issubset(ids), ids
    assert rg["findings_count"] == 0 and rg["score"] == 100, rg
    r_noscheme = audit_lightdash("LIGHTDASH_SECRET=${K}\nSECURE_COOKIES=true\nSITE_URL=bi.corp.example.com\n")
    assert any(f["rule_id"] == "LD-003" for f in r_noscheme["findings"]), r_noscheme
    print(f"LIGHTDASH AUDITOR SELF-TEST PASS: bad_findings={rb['findings_count']} score={rb['score']}, secure_findings=0 score=100")


def main():
    ap = argparse.ArgumentParser(description="Offline Lightdash .env BI Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to Lightdash .env file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        _self_test()
        return
    if not args.file:
        ap.error("Provide a file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_lightdash(f.read())
    print(json.dumps(res, indent=2))
    sys.exit(1 if any(x["severity"] in ("CRITICAL", "HIGH") for x in res["findings"]) else 0)


if __name__ == "__main__":
    main()
