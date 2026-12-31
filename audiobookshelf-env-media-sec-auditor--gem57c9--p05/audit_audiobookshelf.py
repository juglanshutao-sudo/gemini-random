#!/usr/bin/env python3
"""Audiobookshelf .env & deployment security configuration auditor (offline)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse

PLACEHOLDER_WORDS = {
    "changeme", "change_me", "secret", "password", "admin", "test", "default",
    "example", "placeholder", "your_secret_here", "supersecret", "audiobookshelf",
    "123456", "12345678", "qwerty", "none", "null", "replace_me",
}

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0", "abs", "audiobookshelf"}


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


def _is_weak_secret(val: str, min_len: int = 32) -> Tuple[bool, str]:
    if not val:
        return True, "empty secret"
    low = val.lower()
    if low in PLACEHOLDER_WORDS or any(w in low for w in ("changeme", "replace_me", "your_secret", "example")):
        return True, "placeholder/default secret value"
    if len(val) < min_len:
        return True, f"length {len(val)} < {min_len}"
    if len(set(val)) < 8:
        return True, "low character diversity (<8 unique chars)"
    return False, ""


def _safe_url(raw: str):
    try:
        return urlparse(raw)
    except ValueError:
        return None


def audit_env(env: Dict[str, str]) -> Dict[str, object]:
    findings: List[Dict[str, str]] = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str) -> None:
        findings.append({
            "id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    # 1. JWT / Token secret
    token_secret = env.get("TOKEN_SECRET") or env.get("JWT_SECRET_KEY") or ""
    token_key = "TOKEN_SECRET" if env.get("TOKEN_SECRET") else ("JWT_SECRET_KEY" if env.get("JWT_SECRET_KEY") else "TOKEN_SECRET")
    if token_secret:
        weak, reason = _is_weak_secret(token_secret, 32)
        if weak:
            add("ABS-001", "CRITICAL", token_key,
                f"Signing secret is weak ({reason}).",
                "Generate a 32+ byte random hex/base64 secret (e.g. `openssl rand -hex 32`).")
    else:
        add("ABS-001", "HIGH", "TOKEN_SECRET",
            "No explicit TOKEN_SECRET configured; relying on auto-generated DB secret may complicate rotation.",
            "Set a strong persistent TOKEN_SECRET (32+ random chars) or verify DB encryption & backup access.")

    # 2. Auth disabled / dangerous iframe / wildcard CORS
    if env.get("DISABLE_AUTH", "").lower() in ("1", "true", "yes"):
        add("ABS-002", "CRITICAL", "DISABLE_AUTH",
            "Authentication is explicitly disabled.",
            "Remove DISABLE_AUTH or set to false unless strictly behind an authenticated zero-trust proxy.")

    if env.get("ALLOW_IFRAME", "").lower() in ("1", "true", "yes"):
        add("ABS-003", "MEDIUM", "ALLOW_IFRAME",
            "ALLOW_IFRAME=true weakens clickjacking protection (X-Frame-Options / frame-ancestors).",
            "Disable ALLOW_IFRAME unless embedding in a trusted same-origin portal with CSP frame-ancestors.")

    cors = env.get("CORS_ORIGIN", "").strip()
    if "*" in [o.strip() for o in cors.split(",")]:
        add("ABS-004", "HIGH", "CORS_ORIGIN",
            "CORS_ORIGIN is set to wildcard '*', exposing authenticated API endpoints to cross-origin requests.",
            "Restrict CORS_ORIGIN to the exact trusted frontend origin URL.")

    # 3. Root container execution (PUID/PGID)
    puid = env.get("PUID", "").strip()
    pgid = env.get("PGID", "").strip()
    if puid == "0" or pgid == "0":
        add("ABS-005", "HIGH", "PUID/PGID",
            f"Container configured to run as root (PUID={puid or 'unset'}, PGID={pgid or 'unset'}).",
            "Use a dedicated non-root UID/GID (e.g. 1000:1000) with minimal filesystem permissions.")

    # 4. OIDC / Public URL plaintext HTTP check
    for url_key in ("PUBLIC_URL", "OIDC_ISSUER_URL", "OIDC_AUTHORIZATION_URL", "OIDC_TOKEN_URL"):
        raw_u = env.get(url_key, "").strip()
        if not raw_u:
            continue
        parsed = _safe_url(raw_u)
        if parsed is None or not parsed.scheme or not parsed.hostname:
            add("ABS-006", "MEDIUM", url_key,
                f"Malformed URL in {url_key}: '{raw_u}'.",
                f"Provide a valid https:// URL for {url_key}.")
        elif parsed.scheme == "http" and (parsed.hostname or "").lower() not in LOCAL_HOSTS:
            add("ABS-006", "HIGH", url_key,
                f"Non-local {url_key} uses unencrypted HTTP ({parsed.hostname}).",
                f"Serve {url_key} over HTTPS with valid TLS certificates.")

    # 5. OIDC client secret strength if OIDC enabled
    if env.get("OIDC_CLIENT_ID"):
        oidc_sec = env.get("OIDC_CLIENT_SECRET", "").strip()
        if not oidc_sec:
            add("ABS-007", "HIGH", "OIDC_CLIENT_SECRET",
                "OIDC_CLIENT_ID is set but OIDC_CLIENT_SECRET is empty or missing.",
                "Configure a strong OIDC_CLIENT_SECRET from your identity provider.")
        else:
            weak, reason = _is_weak_secret(oidc_sec, 20)
            if weak:
                add("ABS-007", "HIGH", "OIDC_CLIENT_SECRET",
                    f"OIDC_CLIENT_SECRET appears weak ({reason}).",
                    "Rotate the OIDC client secret at your identity provider.")

    # 6. Verbose logging in production
    log_level = env.get("LOG_LEVEL", "").strip().lower()
    if log_level in ("debug", "trace", "0", "1"):
        add("ABS-008", "LOW", "LOG_LEVEL",
            f"Verbose LOG_LEVEL='{env['LOG_LEVEL']}' may leak tokens, paths, or user metadata in logs.",
            "Use LOG_LEVEL=info or warn in production deployments.")

    # 7. Unbound host exposure without reverse proxy note
    host = env.get("HOST", "").strip()
    if host in ("0.0.0.0", "::"):
        add("ABS-009", "LOW", "HOST",
            f"Server binds to all interfaces ({host}). Ensure port {env.get('PORT', '13378')} is not directly internet-exposed without TLS.",
            "Bind to 127.0.0.1 behind a TLS-terminating reverse proxy or enforce host firewall rules.")

    # 8. Backup / config path overlap risk
    cfg_path = env.get("CONFIG_PATH", "").strip().rstrip("/")
    meta_path = env.get("METADATA_PATH", "").strip().rstrip("/")
    if cfg_path and meta_path and cfg_path == meta_path:
        add("ABS-010", "MEDIUM", "CONFIG_PATH/METADATA_PATH",
            "CONFIG_PATH and METADATA_PATH point to the same directory, risking DB/cache backup contention.",
            "Separate CONFIG_PATH (e.g. /config) and METADATA_PATH (e.g. /metadata).")

    weights = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    counts = {lvl: sum(1 for f in findings if f["severity"] == lvl) for lvl in weights}
    return {"score": score, "counts": counts, "findings": findings, "parsed_keys": len(env)}


def run_self_test() -> None:
    insecure = """
    export TOKEN_SECRET="changeme"
    DISABLE_AUTH=true
    ALLOW_IFRAME=true
    CORS_ORIGIN=*
    PUID=0
    PUBLIC_URL=http://books.example.org
    OIDC_ISSUER_URL=http://[::bad
    LOG_LEVEL=DEBUG
    HOST=0.0.0.0
    CONFIG_PATH=/data
    METADATA_PATH=/data # same dir
    """
    res_bad = audit_env(parse_env_text(insecure))
    ids_bad = {f["id"] for f in res_bad["findings"]}
    expected = {"ABS-001", "ABS-002", "ABS-003", "ABS-004", "ABS-005", "ABS-006", "ABS-008", "ABS-009", "ABS-010"}
    assert expected.issubset(ids_bad), f"Missing rules: {expected - ids_bad}"
    assert res_bad["score"] == 0, f"Expected score 0, got {res_bad['score']}"

    hardened = """
    TOKEN_SECRET='9f8e7d6c5b4a39281716151413121110aabbccddeeff00112233445566778899'
    DISABLE_AUTH=false
    ALLOW_IFRAME=false
    CORS_ORIGIN=https://books.example.org
    PUID=1000
    PGID=1000
    PUBLIC_URL=https://books.example.org
    LOG_LEVEL=info
    HOST=127.0.0.1
    CONFIG_PATH=/config
    METADATA_PATH=/metadata
    """
    res_ok = audit_env(parse_env_text(hardened))
    assert res_ok["score"] == 100 and not res_ok["findings"], f"Unexpected findings: {res_ok}"
    print(f"SELF-TEST PASS: insecure_findings={len(res_bad['findings'])}, hardened_score={res_ok['score']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audiobookshelf .env security configuration auditor")
    ap.add_argument("env_file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.env_file:
        ap.error("Provide an env_file path or --self-test")
    text = Path(args.env_file).read_text(encoding="utf-8")
    report = audit_env(parse_env_text(text))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Audiobookshelf Security Score: {report['score']}/100 ({report['counts']})")
        for f in report["findings"]:
            print(f"  [{f['severity']}] {f['id']} ({f['key']}): {f['message']}")
    return 0 if report["counts"]["CRITICAL"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
