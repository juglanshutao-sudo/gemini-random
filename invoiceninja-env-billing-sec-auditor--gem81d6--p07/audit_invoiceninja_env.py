#!/usr/bin/env python3
"""Offline security auditor for Invoice Ninja .env (Laravel self-hosted billing platform)."""
from __future__ import annotations
import argparse, base64, json, re
from pathlib import Path
from typing import Dict, List, Any
from urllib.parse import urlparse

SEVERITY_WEIGHT = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 4}
WEAK_SECRETS = {"", "ninja", "password", "secret", "changeme", "root", "test", "123456", "invoiceninja"}

def parse_dotenv(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        val = v.strip()
        if val and val[0] in ('"', "'"):
            q = val[0]
            out_chars, escaped, closed = [], False, False
            for ch in val[1:]:
                if q == '"' and not escaped and ch == "\\":
                    escaped = True
                    continue
                if escaped:
                    out_chars.append(ch)
                    escaped = False
                    continue
                if ch == q:
                    closed = True
                    break
                out_chars.append(ch)
            if closed:
                val = "".join(out_chars)
            elif " #" in val:
                val = val.split(" #", 1)[0].strip()
        else:
            if " #" in val:
                val = val.split(" #", 1)[0].strip()
        env[key] = val
    return env

def _is_true(val: str | None, default: bool = False) -> bool:
    if val is None: return default
    low = val.strip().lower()
    if low in ("true", "1", "yes", "on"): return True
    if low in ("false", "0", "no", "off"): return False
    return default

def audit_invoiceninja_env(text: str) -> Dict[str, Any]:
    env = parse_dotenv(text)
    findings: List[Dict[str, str]] = []
    if not env:
        return {"score": 100, "grade": "A", "finding_count": 0, "findings": [], "parsed_keys": 0}

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    # 1. APP_DEBUG
    if _is_true(env.get("APP_DEBUG"), False):
        add("INJ-001", "CRITICAL", "APP_DEBUG",
            "APP_DEBUG=true exposes Laravel Ignition stack traces, DB credentials, and APP_KEY on errors.",
            "Set `APP_DEBUG=false` in production.")

    # 2. APP_ENV
    app_env = env.get("APP_ENV", "production").strip().lower()
    if app_env != "production":
        add("INJ-002", "HIGH", "APP_ENV",
            f"APP_ENV='{app_env}' is not 'production'; security hardening and caching safeguards may be weakened.",
            "Set `APP_ENV=production`.")

    # 3. APP_URL scheme
    app_url = env.get("APP_URL", "").strip()
    if app_url:
        try:
            u = urlparse(app_url)
            if u.scheme.lower() != "https" or not u.netloc:
                add("INJ-003", "HIGH", "APP_URL",
                    f"APP_URL uses '{u.scheme or 'missing'}' instead of 'https', exposing invoice payment portals and tokens.",
                    "Set `APP_URL=https://billing.yourdomain.com`.")
        except ValueError:
            add("INJ-003", "HIGH", "APP_URL",
                "APP_URL is malformed and cannot be parsed as a valid HTTPS URL.",
                "Set a valid `https://` URL for `APP_URL`.")

    # 4. REQUIRE_HTTPS
    if "REQUIRE_HTTPS" in env and not _is_true(env.get("REQUIRE_HTTPS"), True):
        add("INJ-004", "HIGH", "REQUIRE_HTTPS",
            "REQUIRE_HTTPS=false allows unencrypted HTTP access to billing dashboards and payment links.",
            "Set `REQUIRE_HTTPS=true`.")

    # 5. APP_KEY validity (base64:32-byte key)
    app_key = env.get("APP_KEY", "").strip()
    key_ok = False
    if app_key.startswith("base64:"):
        try:
            raw = base64.b64decode(app_key[7:], validate=True)
            key_ok = len(raw) >= 32
        except Exception:
            key_ok = False
    elif len(app_key) >= 32 and app_key.lower() not in WEAK_SECRETS:
        key_ok = True
    if not key_ok:
        add("INJ-005", "CRITICAL", "APP_KEY",
            "APP_KEY is missing, placeholder, or shorter than 256 bits (32 bytes), compromising encrypted payment gateway tokens.",
            "Generate a fresh 256-bit key with `php artisan key:generate --show`.")

    # 6. DB_PASSWORD strength
    db_pass = env.get("DB_PASSWORD", "")
    if db_pass.strip().lower() in WEAK_SECRETS or len(db_pass) < 12:
        add("INJ-006", "CRITICAL", "DB_PASSWORD",
            "Database password is missing, default ('ninja'), or shorter than 12 characters.",
            "Use a unique >=16-character random password for `DB_PASSWORD`.")

    # 7. TRUSTED_PROXIES wildcard
    tp = env.get("TRUSTED_PROXIES", "").strip()
    tp_tokens = [t.strip() for t in re.split(r"[,\s]+", tp) if t.strip()]
    if any(t in ("*", "**", "0.0.0.0/0", "::/0") for t in tp_tokens):
        add("INJ-007", "MEDIUM", "TRUSTED_PROXIES",
            f"TRUSTED_PROXIES='{tp}' trusts forwarded headers from any IP, enabling IP spoofing and rate-limit bypass.",
            "Set `TRUSTED_PROXIES` to the exact IP/CIDR of your reverse proxy.")

    # 8. API_SECRET weak or absent
    api_sec = env.get("API_SECRET", "").strip()
    if api_sec and (api_sec.lower() in WEAK_SECRETS or len(api_sec) < 16):
        add("INJ-008", "HIGH", "API_SECRET",
            "API_SECRET is configured with a weak or short (<16 char) value.",
            "Generate a high-entropy >=32-char `API_SECRET` or remove if unused.")

    penalty = sum(SEVERITY_WEIGHT[f["severity"]] for f in findings)
    score = max(0, 100 - penalty)
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 55 else "D" if score >= 35 else "F"
    return {
        "score": score, "grade": grade,
        "finding_count": len(findings), "findings": findings,
        "parsed_keys": len(env),
    }

def run_self_tests() -> None:
    good_key = "base64:" + base64.b64encode(b"0123456789abcdef0123456789abcdef").decode()
    hardened = f"""
export APP_ENV=production
APP_DEBUG=false
APP_URL="https://billing.example.org"
REQUIRE_HTTPS=true
APP_KEY="{good_key}"
DB_PASSWORD="Sup3rStr0ng!BillingPass#2027"
TRUSTED_PROXIES=127.0.0.1
API_SECRET="abcdef0123456789abcdef0123456789"
"""
    r_ok = audit_invoiceninja_env(hardened)
    assert r_ok["finding_count"] == 0 and r_ok["score"] == 100, r_ok

    insecure = """
APP_ENV=local
APP_DEBUG=true
APP_URL=http://billing.example.org
REQUIRE_HTTPS=false
APP_KEY=base64:shortkey
DB_PASSWORD=ninja
TRUSTED_PROXIES=*
API_SECRET=secret
"""
    r_bad = audit_invoiceninja_env(insecure)
    ids = {f["id"] for f in r_bad["findings"]}
    expected = {f"INJ-00{i}" for i in range(1, 9)}
    assert ids == expected, f"Mismatch: {ids} vs {expected}"
    assert r_bad["grade"] == "F"
    assert audit_invoiceninja_env("# empty\n")["finding_count"] == 0
    print(f"INVOICENINJA_AUDIT_PASS: hardened={r_ok['score']} insecure={r_bad['score']}({len(ids)} findings)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("envfile", nargs="?")
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    if args.test or not args.envfile:
        run_self_tests()
    else:
        print(json.dumps(audit_invoiceninja_env(Path(args.envfile).read_text(encoding="utf-8")), indent=2))
