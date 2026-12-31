#!/usr/bin/env python3
"""
P07: Pixelfed Self-Hosted Fediverse Photo Platform .env Security Auditor
Audits Laravel-based Pixelfed .env files for real-world deployment vulnerabilities:
- PX-01 (CRITICAL): APP_DEBUG=true in production (exposes stack traces, DB creds & APP_KEY)
- PX-02 (CRITICAL): Missing, non-base64, short, or low-entropy APP_KEY
- PX-03 (CRITICAL): Non-HTTPS APP_URL or APP_ENV != production
- PX-04 (HIGH): Weak/default DB_PASSWORD or REDIS_PASSWORD missing/weak
- PX-05 (HIGH): SESSION_SECURE_COOKIE != true or SESSION_HTTP_ONLY == false
- PX-06 (MEDIUM): OPEN_REGISTRATION=true without email verification (ENFORCE_EMAIL_VERIFICATION != true)
- PX-07 (MEDIUM): TRUST_PROXIES set to wildcard (*, **, 0.0.0.0/0, ::/0) allowing X-Forwarded-For spoofing
"""
import argparse
import base64
import json
import re
import sys

WEAK = {"", "secret", "password", "pixelfed", "changeme", "123456", "root", "admin", "null"}
UNSAFE_PROXIES = {"*", "**", "0.0.0.0/0", "::/0"}


def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export\s+", "", line)
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if v and v[0] in ("'", '"'):
            quote = v[0]
            end_idx = v.find(quote, 1)
            if end_idx != -1:
                v = v[1:end_idx]
            else:
                v = v[1:]
        else:
            # Strip unquoted inline comments preceded by whitespace or standalone #
            if "#" in v:
                v = v.split("#", 1)[0].strip()
        env[k] = v
    return env


def audit_pixelfed_env(text: str) -> dict:
    env = parse_env(text)
    findings = []

    if env.get("APP_DEBUG", "").lower() == "true":
        findings.append({
            "id": "PX-01", "severity": "CRITICAL", "key": "APP_DEBUG",
            "message": "APP_DEBUG=true exposes Laravel Ignition stack traces and environment secrets to remote attackers."
        })

    app_key = env.get("APP_KEY", "")
    valid_key = False
    if app_key.startswith("base64:"):
        try:
            raw_k = base64.b64decode(app_key[7:], validate=True)
            valid_key = len(raw_k) >= 32 and len(set(raw_k)) >= 8
        except Exception:
            valid_key = False
    if not valid_key:
        findings.append({
            "id": "PX-02", "severity": "CRITICAL", "key": "APP_KEY",
            "message": "APP_KEY is missing, invalid base64, shorter than 32 bytes, or low-entropy (run php artisan key:generate)."
        })

    app_url = env.get("APP_URL", "")
    if not app_url.lower().startswith("https://") or env.get("APP_ENV", "").lower() != "production":
        findings.append({
            "id": "PX-03", "severity": "CRITICAL", "key": "APP_URL/APP_ENV",
            "message": f"Production Pixelfed requires APP_ENV=production and HTTPS APP_URL (got APP_ENV='{env.get('APP_ENV','')}', APP_URL='{app_url}')."
        })

    db_pass = env.get("DB_PASSWORD", "")
    redis_pass = env.get("REDIS_PASSWORD", "")
    if db_pass.lower() in WEAK or len(db_pass) < 12 or redis_pass.lower() in WEAK or len(redis_pass) < 12:
        findings.append({
            "id": "PX-04", "severity": "HIGH", "key": "DB_PASSWORD/REDIS_PASSWORD",
            "message": "DB_PASSWORD or REDIS_PASSWORD is missing, null, default, or shorter than 12 characters."
        })

    if env.get("SESSION_SECURE_COOKIE", "").lower() != "true" or env.get("SESSION_HTTP_ONLY", "true").lower() == "false":
        findings.append({
            "id": "PX-05", "severity": "HIGH", "key": "SESSION_SECURE_COOKIE",
            "message": "SESSION_SECURE_COOKIE must be true and SESSION_HTTP_ONLY must not be false."
        })

    if env.get("OPEN_REGISTRATION", "").lower() == "true" and env.get("ENFORCE_EMAIL_VERIFICATION", "").lower() != "true":
        findings.append({
            "id": "PX-06", "severity": "MEDIUM", "key": "OPEN_REGISTRATION",
            "message": "OPEN_REGISTRATION=true without ENFORCE_EMAIL_VERIFICATION=true invites automated spam-bot signups."
        })

    trust_tokens = {t.strip() for t in env.get("TRUST_PROXIES", "").split(",") if t.strip()}
    if trust_tokens & UNSAFE_PROXIES:
        findings.append({
            "id": "PX-07", "severity": "MEDIUM", "key": "TRUST_PROXIES",
            "message": f"TRUST_PROXIES contains wildcard/all-network entry ({sorted(trust_tokens & UNSAFE_PROXIES)}), allowing X-Forwarded-For rate-limit bypass."
        })

    score = max(0, 100 - sum(30 if f["severity"] == "CRITICAL" else 18 if f["severity"] == "HIGH" else 10 for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


INSECURE_SAMPLE = """
export APP_NAME=Pixelfed
APP_ENV=local # dev mode
APP_KEY=base64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=
APP_DEBUG=true # inline comment
APP_URL=http://photos.example.org
DB_PASSWORD=secret
REDIS_PASSWORD=null
SESSION_SECURE_COOKIE=false
SESSION_HTTP_ONLY=false
OPEN_REGISTRATION=true
ENFORCE_EMAIL_VERIFICATION=false
TRUST_PROXIES=0.0.0.0/0
"""

HARDENED_SAMPLE = """
export APP_NAME=Pixelfed
APP_ENV=production # live
APP_KEY=base64:mK9v2pL8qR4mX7zW3nT6yU1bV5cD0eF2gH4jK6lM8nP=
APP_DEBUG=false
APP_URL=https://photos.example.org
DB_PASSWORD="G8v!2kL9#pR4$mX7zW3n"
REDIS_PASSWORD="Q5t!7cF2@hJ9$wN8vB4k"
SESSION_SECURE_COOKIE=true
SESSION_HTTP_ONLY=true
OPEN_REGISTRATION=true
ENFORCE_EMAIL_VERIFICATION=true
TRUST_PROXIES=127.0.0.1
"""


def run_self_test():
    bad = audit_pixelfed_env(INSECURE_SAMPLE)
    good = audit_pixelfed_env(HARDENED_SAMPLE)
    bad_ids = {f["id"] for f in bad["findings"]}
    expected = {"PX-01", "PX-02", "PX-03", "PX-04", "PX-05", "PX-06", "PX-07"}
    assert bad_ids == expected, f"Expected {expected}, got {bad_ids}"
    assert good["finding_count"] == 0 and good["score"] == 100, f"Hardened false positive: {good}"
    print(f"PIXELFED AUDITOR SELF-TEST PASS: insecure_findings={bad['finding_count']} (score={bad['score']}), hardened_findings={good['finding_count']} (score={good['score']})")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Pixelfed .env Security Auditor")
    p.add_argument("file", nargs="?", help="Path to .env")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        run_self_test()
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as fh:
            print(json.dumps(audit_pixelfed_env(fh.read()), ensure_ascii=False, indent=2))
    else:
        p.print_help()
        sys.exit(1)
