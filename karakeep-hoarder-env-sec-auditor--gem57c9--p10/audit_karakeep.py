#!/usr/bin/env python3
"""Karakeep (formerly Hoarder) .env security configuration auditor (offline)."""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse

WEAK_SECRETS = {
    "changeme", "secret", "hoarder", "karakeep", "masterkey", "password",
    "supersecret", "example", "test", "default", "replace_me", "123456",
}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "meilisearch", "chrome", "ollama", "web"}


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
    if low in WEAK_SECRETS or any(w in low for w in ("changeme", "replace_me", "example", "your_")):
        return True
    return len(set(val)) < 8


def audit_env(env: Dict[str, str]) -> Dict[str, object]:
    findings: List[Dict[str, str]] = []

    def add(rid: str, sev: str, key: str, msg: str, fix: str) -> None:
        findings.append({"id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    # 1. NEXTAUTH_SECRET
    ns = env.get("NEXTAUTH_SECRET", "")
    if not ns:
        add("KK-001", "CRITICAL", "NEXTAUTH_SECRET",
            "NEXTAUTH_SECRET is missing; session JWTs cannot be securely signed.",
            "Generate a 36+ char random secret (`openssl rand -base64 36`).")
    elif _weak(ns, 32):
        add("KK-001", "CRITICAL", "NEXTAUTH_SECRET",
            "NEXTAUTH_SECRET is weak, placeholder, or shorter than 32 chars.",
            "Rotate NEXTAUTH_SECRET to 32+ cryptographically random characters.")

    # 2. MEILI_MASTER_KEY
    mk = env.get("MEILI_MASTER_KEY", "")
    if env.get("MEILI_ADDR") or "MEILI_MASTER_KEY" in env:
        if _weak(mk, 16):
            add("KK-002", "CRITICAL", "MEILI_MASTER_KEY",
                "MEILI_MASTER_KEY is missing or weak (<16 chars), leaving Meilisearch index unprotected.",
                "Set a strong random MEILI_MASTER_KEY (`openssl rand -base64 36`).")

    # 3. NEXTAUTH_URL HTTPS check
    nu = env.get("NEXTAUTH_URL", "").strip()
    if nu:
        try:
            p = urlparse(nu)
        except ValueError:
            p = None
        if p is None or not p.scheme or not p.hostname:
            add("KK-003", "MEDIUM", "NEXTAUTH_URL", "Malformed NEXTAUTH_URL.", "Set NEXTAUTH_URL to https://your-domain.")
        elif p.scheme == "http" and (p.hostname or "").lower() not in LOCAL_HOSTS:
            add("KK-003", "HIGH", "NEXTAUTH_URL",
                f"Non-local NEXTAUTH_URL uses plaintext HTTP ({p.hostname}), exposing session cookies.",
                "Use HTTPS for NEXTAUTH_URL behind a TLS reverse proxy.")

    # 4. Open signups
    if env.get("DISABLE_SIGNUPS", "").strip().lower() not in ("true", "1", "yes"):
        add("KK-004", "MEDIUM", "DISABLE_SIGNUPS",
            "Public user signups are not disabled (DISABLE_SIGNUPS != true).",
            "Set DISABLE_SIGNUPS=true on personal/private Karakeep instances.")

    # 5. Dangerous OAuth email account linking
    if env.get("OAUTH_ALLOW_DANGEROUS_EMAIL_ACCOUNT_LINKING", "").strip().lower() in ("true", "1", "yes"):
        add("KK-005", "HIGH", "OAUTH_ALLOW_DANGEROUS_EMAIL_ACCOUNT_LINKING",
            "Dangerous OAuth email account linking is enabled, risking account takeover if IdP emails are unverified.",
            "Disable OAUTH_ALLOW_DANGEROUS_EMAIL_ACCOUNT_LINKING unless IdP strictly enforces verified emails.")

    # 6. Remote unencrypted Meilisearch / Ollama / OAuth endpoints
    for uk in ("MEILI_ADDR", "OLLAMA_BASE_URL", "OAUTH_WELLKNOWN_URL"):
        raw_u = env.get(uk, "").strip()
        if not raw_u:
            continue
        try:
            p = urlparse(raw_u)
        except ValueError:
            p = None
        if p is None or not p.scheme or not p.hostname:
            add("KK-006", "MEDIUM", uk, f"Malformed URL in {uk}.", f"Use a valid URL for {uk}.")
        elif p.scheme == "http" and (p.hostname or "").lower() not in LOCAL_HOSTS:
            add("KK-006", "HIGH", uk,
                f"Remote service {uk} ({p.hostname}) uses plaintext HTTP.",
                f"Use HTTPS or an internal Docker/private network for {uk}.")

    # 7. Crawler SSRF / unrestricted asset size
    max_mb_raw = env.get("MAX_ASSET_SIZE_MB", "").strip()
    if max_mb_raw:
        try:
            max_mb = float(max_mb_raw)
            if not math.isfinite(max_mb) or max_mb <= 0:
                add("KK-007", "LOW", "MAX_ASSET_SIZE_MB",
                    f"Invalid non-positive or non-finite MAX_ASSET_SIZE_MB='{max_mb_raw}'.",
                    "Set MAX_ASSET_SIZE_MB to a positive finite integer (e.g. 50).")
            elif max_mb > 250:
                add("KK-007", "MEDIUM", "MAX_ASSET_SIZE_MB",
                    f"MAX_ASSET_SIZE_MB={max_mb_raw} is very large (>250 MB), risking disk exhaustion via crawler/uploads.",
                    "Cap MAX_ASSET_SIZE_MB to a reasonable limit (e.g. 50).")
        except ValueError:
            add("KK-007", "LOW", "MAX_ASSET_SIZE_MB",
                f"Non-numeric MAX_ASSET_SIZE_MB='{max_mb_raw}'.",
                "Set MAX_ASSET_SIZE_MB to a positive integer.")

    # 8. Crawler SSL verification bypass
    if env.get("CRAWLER_IGNORE_SSL_ERRORS", "").strip().lower() in ("true", "1", "yes"):
        add("KK-008", "HIGH", "CRAWLER_IGNORE_SSL_ERRORS",
            "CRAWLER_IGNORE_SSL_ERRORS=true disables TLS verification for the headless browser crawler.",
            "Set CRAWLER_IGNORE_SSL_ERRORS=false to prevent MITM on archived content.")

    # 9. Verbose logging
    if env.get("LOG_LEVEL", "").strip().lower() in ("debug", "trace"):
        add("KK-009", "LOW", "LOG_LEVEL",
            f"Verbose LOG_LEVEL='{env['LOG_LEVEL']}' may log API keys or private bookmarks.",
            "Set LOG_LEVEL=info or warn in production.")

    weights = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    counts = {lvl: sum(1 for f in findings if f["severity"] == lvl) for lvl in weights}
    return {"score": score, "counts": counts, "findings": findings, "parsed_keys": len(env)}


def run_self_test() -> None:
    bad = """
    export NEXTAUTH_SECRET="hoarder"
    MEILI_ADDR=http://search.public.example.com:7700
    MEILI_MASTER_KEY=short
    NEXTAUTH_URL=http://bookmarks.example.com
    DISABLE_SIGNUPS=false
    OAUTH_ALLOW_DANGEROUS_EMAIL_ACCOUNT_LINKING=true
    MAX_ASSET_SIZE_MB=500
    CRAWLER_IGNORE_SSL_ERRORS=true
    LOG_LEVEL=debug
    """
    rb = audit_env(parse_env_text(bad))
    ids = {f["id"] for f in rb["findings"]}
    expected = {f"KK-{i:03d}" for i in range(1, 10)}
    assert ids == expected, f"Mismatch: {expected ^ ids}"
    assert rb["score"] == 0

    good = """
    NEXTAUTH_SECRET='K9m2Np5Qr8St1Vw4Xy7Za0Bc3De6Fg9Hj2Kl5Mn8Pq1Rs4Tu'
    MEILI_ADDR=http://meilisearch:7700
    MEILI_MASTER_KEY='MeiliKey_2026!#9876543210abcdef'
    NEXTAUTH_URL=https://bookmarks.example.com
    DISABLE_SIGNUPS=true
    OAUTH_ALLOW_DANGEROUS_EMAIL_ACCOUNT_LINKING=false
    MAX_ASSET_SIZE_MB=50
    CRAWLER_IGNORE_SSL_ERRORS=false
    LOG_LEVEL=info
    """
    rg = audit_env(parse_env_text(good))
    assert rg["score"] == 100 and not rg["findings"], rg
    print(f"SELF-TEST PASS: bad_rules={len(ids)}, good_score={rg['score']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Karakeep/Hoarder .env security auditor")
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
        print(f"Karakeep Security Score: {rep['score']}/100 ({rep['counts']})")
        for f in rep["findings"]:
            print(f"  [{f['severity']}] {f['id']} ({f['key']}): {f['message']}")
    return 0 if rep["counts"]["CRITICAL"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
