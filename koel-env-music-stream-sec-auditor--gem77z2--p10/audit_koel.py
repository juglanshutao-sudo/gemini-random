#!/usr/bin/env python3
"""Koel .env Music Streaming Server Security Auditor (Batch 77 P10)."""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

def parse_env_text(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export ") or line.startswith("export	"):
            line = line[6:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if not k:
            continue
        if v and v[0] in ("'", '"'):
            q = v[0]
            out = []
            i = 1
            n = len(v)
            closed = False
            while i < n:
                ch = v[i]
                if q == '"' and ch == "\\" and i + 1 < n:
                    nxt = v[i + 1]
                    if nxt == "n":
                        out.append("\n")
                    elif nxt == "t":
                        out.append("\t")
                    elif nxt in ('"', "\\"):
                        out.append(nxt)
                    else:
                        out.append("\\" + nxt)
                    i += 2
                    continue
                if ch == q:
                    closed = True
                    break
                out.append(ch)
                i += 1
            v = "".join(out) if closed else v
        else:
            out = []
            for i, ch in enumerate(v):
                if ch == "#" and i > 0 and v[i - 1].isspace():
                    break
                out.append(ch)
            v = "".join(out).strip()
        env[k] = v
    return env

def is_weak_secret(val: str, min_len: int = 24) -> bool:
    s = (val or "").strip()
    if len(s) < min_len:
        return True
    low = s.lower()
    weak_tokens = ("changeme", "secret", "password", "example", "default", "inventree", "wekan", "chibisafe", "koel", "test", "123456", "your_", "replace_me", "dummy")
    if any(t in low for t in weak_tokens):
        return True
    if len(set(s)) < 8:
        return True
    return False

def is_loopback_host(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    if not h:
        return False
    return h in ("localhost", "127.0.0.1", "::1", "db", "postgres", "mysql", "mariadb", "mongo", "mongodb", "redis")


def audit_koel(env: dict) -> dict:
    findings = []
    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    if env.get("APP_DEBUG", "false").lower() in ("true", "1", "yes"):
        add("KOL-01", "CRITICAL", "Laravel APP_DEBUG enabled",
            "APP_DEBUG=true exposes Ignition/Whoops stack traces and full .env secrets on error.",
            "Set APP_DEBUG=false in production.")

    if env.get("APP_ENV", "production").lower() in ("local", "dev", "development", "testing"):
        add("KOL-02", "HIGH", "Non-production APP_ENV",
            f"APP_ENV={env.get('APP_ENV')} weakens Laravel production security defaults.",
            "Set APP_ENV=production.")

    app_key = env.get("APP_KEY", "").strip()
    if not app_key or is_weak_secret(app_key.removeprefix("base64:"), 24):
        add("KOL-03", "CRITICAL", "Missing or weak Laravel APP_KEY",
            "APP_KEY is empty or low entropy, breaking cookie/session encryption.",
            "Run `php artisan key:generate` to create a 32-byte base64 APP_KEY.")

    jwt = env.get("JWT_SECRET", "").strip()
    if is_weak_secret(jwt, 32):
        add("KOL-04", "CRITICAL", "Missing or weak JWT_SECRET",
            f"JWT_SECRET length={len(jwt)} fails >=32-char threshold, risking token forgery.",
            "Run `php artisan koel:generate-jwt-secret` to set a strong JWT_SECRET.")

    app_url = env.get("APP_URL", "").strip()
    force_https = env.get("FORCE_HTTPS", "false").lower()
    if app_url:
        u = urlparse(app_url)
        if u.scheme != "https" and not is_loopback_host(u.hostname or ""):
            add("KOL-05", "HIGH", "Non-HTTPS APP_URL",
                f"APP_URL='{app_url}' serves Koel web/mobile API over plaintext HTTP.",
                "Serve behind TLS and set APP_URL=https://... and FORCE_HTTPS=true.")
    if force_https in ("false", "0", "no") and app_url.lower().startswith("https://"):
        add("KOL-06", "MEDIUM", "FORCE_HTTPS disabled on HTTPS deployment",
            "FORCE_HTTPS=false may generate mixed-content stream URLs behind reverse proxies.",
            "Set FORCE_HTTPS=true.")

    db_host = env.get("DB_HOST", "")
    db_pw = env.get("DB_PASSWORD", "")
    db_sslmode = env.get("DB_SSLMODE", "").strip().lower()
    db_ssl_ca = env.get("MYSQL_ATTR_SSL_CA", "").strip()
    if db_host and is_weak_secret(db_pw, 14):
        add("KOL-07", "HIGH", "Weak or missing DB_PASSWORD",
            "Database password fails minimum length/entropy requirements.",
            "Set a strong >=20-char DB_PASSWORD.")
    tls_enforced = bool(db_ssl_ca) or db_sslmode in ("require", "verify-ca", "verify-full")
    if db_host and not is_loopback_host(db_host) and not tls_enforced:
        add("KOL-08", "HIGH", "Remote database lacks enforced TLS configuration",
            f"Remote DB_HOST='{db_host}' has DB_SSLMODE='{db_sslmode or 'unset'}' and no MYSQL_ATTR_SSL_CA.",
            "Set DB_SSLMODE=require/verify-full or configure MYSQL_ATTR_SSL_CA.")

    cdn = env.get("CDN_URL", "").strip()
    if cdn.lower().startswith("http://"):
        add("KOL-09", "MEDIUM", "Plaintext HTTP CDN_URL",
            f"CDN_URL='{cdn}' causes mixed-content warnings and unencrypted media delivery.",
            "Use https:// for CDN_URL.")

    if "*" in [h.strip() for h in env.get("TRUSTED_HOSTS", "").split(",")]:
        add("KOL-10", "HIGH", "Wildcard TRUSTED_HOSTS",
            "TRUSTED_HOSTS=* allows HTTP Host header spoofing.",
            "Restrict TRUSTED_HOSTS to your exact Koel domain.")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"tool": "koel-env-music-stream-sec-auditor", "score": score, "finding_count": len(findings), "findings": findings}

def self_test():
    bad = """
APP_DEBUG=true
APP_ENV=local
APP_KEY=base64:short
JWT_SECRET=koel_secret
APP_URL=http://music.example.com
FORCE_HTTPS=false
DB_HOST=10.50.0.12
DB_PASSWORD=password
CDN_URL=http://cdn.example.com
TRUSTED_HOSTS=*
"""
    good = """
APP_DEBUG=false
APP_ENV=production
APP_KEY=base64:K8mN2pQ5rT9vW3xZ7bC4fH1jL6nP0sU2yA8dE5gK9mQ=
JWT_SECRET=P9#mL4!vQ7@rN2^xK8$wT5&bC1*fH6(yJ3)zD0_sA4+uE9
APP_URL=https://music.example.com
FORCE_HTTPS=true
DB_HOST=10.50.0.12
DB_PASSWORD=V7#pK3!mR9@xL2^nQ5$tW8&
DB_SSLMODE=verify-full
CDN_URL=https://cdn.example.com
TRUSTED_HOSTS=music.example.com
"""
    rb = audit_koel(parse_env_text(bad))
    rg = audit_koel(parse_env_text(good))
    assert rb["finding_count"] >= 9 and rb["score"] == 0, rb
    assert rg["finding_count"] == 0 and rg["score"] == 100, rg
    print(f"P10 KOEL SELF-TEST PASS: bad={rb['finding_count']} good={rg['score']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    elif args.file:
        res = audit_koel(parse_env_text(Path(args.file).read_text(encoding="utf-8")))
        print(json.dumps(res, indent=2))
        sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)
    else:
        ap.print_help()
