#!/usr/bin/env python3
"""Tandoor Recipes (Django) .env security configuration auditor (offline)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse

WEAK_VALUES = {
    "changeme", "secret", "password", "tandoor", "postgres", "admin",
    "your_secret_key", "django-insecure", "test", "default", "123456",
}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres", "db_recipes"}


def parse_env_text(text: str) -> Dict[str, str]:
    """Parse .env text supporting optional `export`, quotes with trailing comments, and unquoted inline comments."""
    env: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            continue
        val = val.strip()
        if val and val[0] in ("'", '"'):
            q = val[0]
            out = []
            esc = False
            closed = False
            for ch in val[1:]:
                if esc:
                    out.append(ch)
                    esc = False
                elif ch == "\\" and q == '"':
                    esc = True
                elif ch == q:
                    closed = True
                    break
                else:
                    out.append(ch)
            val = "".join(out) if closed else val
        else:
            val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        env[key] = val
    return env


def _weak(val: str, min_len: int) -> bool:
    if not val or len(val) < min_len:
        return True
    low = val.lower()
    if low in WEAK_VALUES or any(w in low for w in ("changeme", "django-insecure", "your_secret", "example")):
        return True
    return len(set(val)) < 8


def audit_env(env: Dict[str, str]) -> Dict[str, object]:
    findings: List[Dict[str, str]] = []

    def add(rid: str, sev: str, key: str, msg: str, fix: str) -> None:
        findings.append({"id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    # 1. SECRET_KEY
    sk = env.get("SECRET_KEY", "")
    if not sk:
        add("TDR-001", "CRITICAL", "SECRET_KEY",
            "Django SECRET_KEY is missing.",
            "Set a 50+ char random SECRET_KEY (`base64 /dev/urandom | head -c50`).")
    elif _weak(sk, 32):
        add("TDR-001", "CRITICAL", "SECRET_KEY",
            "Django SECRET_KEY is weak, short (<32), or uses a default/insecure prefix.",
            "Replace with a 50+ char cryptographically random SECRET_KEY.")

    # 2. DEBUG
    if env.get("DEBUG", "").strip().lower() in ("1", "true", "yes"):
        add("TDR-002", "CRITICAL", "DEBUG",
            "DEBUG=1 exposes Django tracebacks, settings, and environment secrets on errors.",
            "Set DEBUG=0 in production.")

    # 3. ALLOWED_HOSTS
    ah = env.get("ALLOWED_HOSTS", "").strip()
    if not ah or "*" in [h.strip() for h in ah.split(",")]:
        add("TDR-003", "HIGH", "ALLOWED_HOSTS",
            "ALLOWED_HOSTS is empty or contains wildcard '*', enabling HTTP Host header attacks.",
            "Restrict ALLOWED_HOSTS to exact production domain(s).")

    # 4. POSTGRES_PASSWORD & remote DB SSL
    pg_pw = env.get("POSTGRES_PASSWORD", "")
    if env.get("DB_ENGINE", "").endswith("postgresql") or "POSTGRES_HOST" in env or "POSTGRES_PASSWORD" in env:
        if _weak(pg_pw, 16):
            add("TDR-004", "CRITICAL", "POSTGRES_PASSWORD",
                "PostgreSQL password is missing, weak, or shorter than 16 characters.",
                "Use a 20+ char random POSTGRES_PASSWORD.")
        pg_host = env.get("POSTGRES_HOST", "").strip().lower()
        if pg_host and pg_host not in LOCAL_HOSTS:
            sslmode = env.get("POSTGRES_SSLMODE", "").strip().lower()
            if sslmode not in ("require", "verify-ca", "verify-full"):
                add("TDR-005", "HIGH", "POSTGRES_HOST/POSTGRES_SSLMODE",
                    f"Remote PostgreSQL host '{pg_host}' lacks strict TLS (POSTGRES_SSLMODE={sslmode or 'unset'}).",
                    "Set POSTGRES_SSLMODE=verify-full (or at minimum require).")

    # 5. CSRF_TRUSTED_ORIGINS plaintext HTTP
    csrf = env.get("CSRF_TRUSTED_ORIGINS", "").strip()
    if csrf:
        for origin in [o.strip() for o in csrf.split(",") if o.strip()]:
            try:
                p = urlparse(origin)
            except ValueError:
                p = None
            if p is None or not p.scheme or not p.hostname:
                add("TDR-006", "MEDIUM", "CSRF_TRUSTED_ORIGINS",
                    f"Malformed origin '{origin}' in CSRF_TRUSTED_ORIGINS.",
                    "Use full https://domain origins.")
            elif p.scheme == "http" and (p.hostname or "").lower() not in LOCAL_HOSTS:
                add("TDR-006", "HIGH", "CSRF_TRUSTED_ORIGINS",
                    f"Non-local CSRF trusted origin uses HTTP: '{origin}'.",
                    "Serve Tandoor over HTTPS and use https:// in CSRF_TRUSTED_ORIGINS.")

    # 6. GUNICORN_MEDIA
    if env.get("GUNICORN_MEDIA", "").strip().lower() in ("1", "true", "yes"):
        add("TDR-007", "LOW", "GUNICORN_MEDIA",
            "GUNICORN_MEDIA=1 serves user uploads via Gunicorn instead of Nginx/reverse proxy.",
            "Serve /mediafiles via Nginx or object storage in production.")

    # 7. Open signup + social default access
    if env.get("ENABLE_SIGNUP", "").strip().lower() in ("1", "true", "yes"):
        add("TDR-008", "MEDIUM", "ENABLE_SIGNUP",
            "Public account self-registration (ENABLE_SIGNUP=1) is enabled.",
            "Disable ENABLE_SIGNUP unless open public registration is intended.")

    if env.get("SOCIAL_DEFAULT_ACCESS", "").strip().lower() in ("1", "true", "yes"):
        add("TDR-009", "HIGH", "SOCIAL_DEFAULT_ACCESS",
            "SOCIAL_DEFAULT_ACCESS=1 automatically grants space access to any OAuth/OIDC user.",
            "Set SOCIAL_DEFAULT_ACCESS=0 and use explicit invitations.")

    # 8. REMOTE_USER_AUTH
    if env.get("REMOTE_USER_AUTH", "").strip().lower() in ("1", "true", "yes"):
        add("TDR-010", "MEDIUM", "REMOTE_USER_AUTH",
            "REMOTE_USER_AUTH=1 trusts upstream Remote-User header; ensure direct container port is firewalled.",
            "Verify only the authenticating reverse proxy can reach Tandoor and strips client Remote-User headers.")

    weights = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    counts = {lvl: sum(1 for f in findings if f["severity"] == lvl) for lvl in weights}
    return {"score": score, "counts": counts, "findings": findings, "parsed_keys": len(env)}


def run_self_test() -> None:
    bad = """
    export SECRET_KEY="django-insecure-12345"
    DEBUG=1
    ALLOWED_HOSTS=*
    DB_ENGINE=django.db.backends.postgresql
    POSTGRES_HOST=pg.prod.example.com
    POSTGRES_PASSWORD=postgres
    CSRF_TRUSTED_ORIGINS=http://recipes.example.com
    GUNICORN_MEDIA=1
    ENABLE_SIGNUP=1
    SOCIAL_DEFAULT_ACCESS=1
    REMOTE_USER_AUTH=1
    """
    rb = audit_env(parse_env_text(bad))
    ids = {f["id"] for f in rb["findings"]}
    expected = {f"TDR-{i:03d}" for i in range(1, 11)}
    assert ids == expected, f"Mismatch: {expected ^ ids}"
    assert rb["score"] == 0

    good = """
    SECRET_KEY='X9k2Lm8Pq4Rs7Tv1Wx3Yz6Ab0Cd5Ef8Gh2Jk4Mn7Pr9St1Vw3Xy5Za'
    DEBUG=0
    ALLOWED_HOSTS=recipes.example.com
    DB_ENGINE=django.db.backends.postgresql
    POSTGRES_HOST=db_recipes
    POSTGRES_PASSWORD='StrongDbPass_2026!#9482'
    CSRF_TRUSTED_ORIGINS=https://recipes.example.com
    GUNICORN_MEDIA=0
    ENABLE_SIGNUP=0
    SOCIAL_DEFAULT_ACCESS=0
    REMOTE_USER_AUTH=0
    """
    rg = audit_env(parse_env_text(good))
    assert rg["score"] == 100 and not rg["findings"], rg
    print(f"SELF-TEST PASS: bad_rules={len(ids)}, good_score={rg['score']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Tandoor Recipes .env security auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.env_file:
        ap.error("Provide an env_file path or --self-test")
    rep = audit_env(parse_env_text(Path(args.env_file).read_text(encoding="utf-8")))
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    else:
        print(f"Tandoor Security Score: {rep['score']}/100 ({rep['counts']})")
        for f in rep["findings"]:
            print(f"  [{f['severity']}] {f['id']} ({f['key']}): {f['message']}")
    return 0 if rep["counts"]["CRITICAL"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
