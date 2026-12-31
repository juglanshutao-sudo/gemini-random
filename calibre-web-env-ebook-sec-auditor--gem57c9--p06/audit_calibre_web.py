#!/usr/bin/env python3
"""Calibre-Web .env & container runtime security configuration auditor (offline)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse

WEAK_SECRETS = {
    "changeme", "secret", "calibre", "calibre-web", "password", "default",
    "test", "dev", "example", "123456", "12345678", "replace_me",
}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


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


def audit_env(env: Dict[str, str]) -> Dict[str, object]:
    findings: List[Dict[str, str]] = []

    def add(rid: str, sev: str, key: str, msg: str, fix: str) -> None:
        findings.append({"id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    # 1. OAUTHLIB_INSECURE_TRANSPORT
    if env.get("OAUTHLIB_INSECURE_TRANSPORT", "").strip().lower() in ("1", "true", "yes"):
        add("CW-001", "CRITICAL", "OAUTHLIB_INSECURE_TRANSPORT",
            "OAuth2 is explicitly allowed over plaintext HTTP, exposing OAuth tokens to interception.",
            "Remove OAUTHLIB_INSECURE_TRANSPORT or set to 0 behind an HTTPS reverse proxy.")

    # 2. Flask / Werkzeug debug exposure
    if env.get("FLASK_DEBUG", "").strip().lower() in ("1", "true", "yes") or env.get("FLASK_ENV", "").strip().lower() == "development":
        add("CW-002", "CRITICAL", "FLASK_DEBUG/FLASK_ENV",
            "Flask debug/development mode is enabled, risking interactive Werkzeug RCE console exposure.",
            "Set FLASK_DEBUG=0 and FLASK_ENV=production.")

    if env.get("WERKZEUG_DEBUG_PIN", "").strip().lower() == "off":
        add("CW-003", "CRITICAL", "WERKZEUG_DEBUG_PIN",
            "WERKZEUG_DEBUG_PIN=off disables debugger PIN protection.",
            "Unset WERKZEUG_DEBUG_PIN and disable debug mode.")

    # 3. Root UID/GID
    if env.get("PUID", "").strip() == "0" or env.get("PGID", "").strip() == "0":
        add("CW-004", "HIGH", "PUID/PGID",
            "Container runs as root (UID/GID 0).",
            "Set non-root PUID and PGID (e.g. 1000).")

    # 4. SECRET_KEY / SESSION_COOKIE_SECURE
    sec = env.get("SECRET_KEY", "").strip()
    if not sec or sec.lower() in WEAK_SECRETS or len(sec) < 32 or len(set(sec)) < 8:
        add("CW-005", "HIGH", "SECRET_KEY",
            "SECRET_KEY is missing, short, low-entropy, or a default placeholder.",
            "Use a 32+ char cryptographically random SECRET_KEY.")

    if env.get("SESSION_PROTECTION", "").strip().lower() in ("none", "off", "false", "0"):
        add("CW-006", "HIGH", "SESSION_PROTECTION",
            "Flask-Login SESSION_PROTECTION is disabled, weakening session hijacking defense.",
            "Set SESSION_PROTECTION=strong (or basic behind dynamic mobile IPs).")

    # 5. Reverse proxy auth header trust without proxy hardening
    if env.get("REVERSE_PROXY_LOGIN_HEADER", "").strip():
        if env.get("TRUSTED_PROXY_COUNT", "").strip() in ("", "0"):
            add("CW-007", "HIGH", "REVERSE_PROXY_LOGIN_HEADER",
                "Reverse-proxy header login enabled without explicit TRUSTED_PROXY_COUNT.",
                "Restrict direct container port access and set TRUSTED_PROXY_COUNT accurately.")

    # 6. DOCKER_MODS unpinned / arbitrary remote mods
    mods = env.get("DOCKER_MODS", "").strip()
    if mods:
        unpinned = [m.strip() for m in mods.split("|") if m.strip() and (":latest" in m.strip() or ("@" not in m.strip() and ":" not in m.strip()))]
        if unpinned:
            add("CW-008", "MEDIUM", "DOCKER_MODS",
                f"DOCKER_MODS contains unpinned mod(s): {', '.join(unpinned)}, creating supply-chain drift risk.",
                "Pin every DOCKER_MODS entry to a specific immutable tag or sha256 digest.")

    # 7. Public/OAuth URL plaintext HTTP check
    for uk in ("CALIBRE_PUBLIC_URL", "OAUTH_REDIRECT_URI"):
        raw_u = env.get(uk, "").strip()
        if not raw_u:
            continue
        try:
            p = urlparse(raw_u)
        except ValueError:
            p = None
        if p is None or not p.scheme or not p.hostname:
            add("CW-009", "MEDIUM", uk, f"Malformed URL in {uk}.", f"Set a valid https:// URL for {uk}.")
        elif p.scheme == "http" and (p.hostname or "").lower() not in LOCAL_HOSTS:
            add("CW-009", "HIGH", uk, f"Non-local {uk} uses plaintext HTTP.", f"Switch {uk} to HTTPS.")

    # 8. Log level
    if env.get("LOG_LEVEL", "").strip().lower() == "debug":
        add("CW-010", "LOW", "LOG_LEVEL",
            "LOG_LEVEL=DEBUG may record sensitive session or SMTP credentials.",
            "Set LOG_LEVEL=INFO or WARNING in production.")

    weights = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    counts = {lvl: sum(1 for f in findings if f["severity"] == lvl) for lvl in weights}
    return {"score": score, "counts": counts, "findings": findings, "parsed_keys": len(env)}


def run_self_test() -> None:
    bad = """
    export OAUTHLIB_INSECURE_TRANSPORT=1
    FLASK_DEBUG=true
    WERKZEUG_DEBUG_PIN=off
    PUID=0
    SECRET_KEY="calibre"
    SESSION_PROTECTION=none
    REVERSE_PROXY_LOGIN_HEADER=X-Remote-User
    DOCKER_MODS=linuxserver/mods:universal-calibre:latest
    CALIBRE_PUBLIC_URL=http://books.myhome.net
    LOG_LEVEL=DEBUG
    """
    rb = audit_env(parse_env_text(bad))
    ids = {f["id"] for f in rb["findings"]}
    expected = {f"CW-{i:03d}" for i in range(1, 11)}
    assert ids == expected, f"Mismatch: {expected ^ ids}"
    assert rb["score"] == 0

    good = """
    OAUTHLIB_INSECURE_TRANSPORT=0
    FLASK_DEBUG=0
    FLASK_ENV=production
    PUID=1000
    PGID=1000
    SECRET_KEY='a1b2c3d4e5f60718293a4b5c6d7e8f90112233445566778899aabbccddeeff00'
    SESSION_PROTECTION=strong
    CALIBRE_PUBLIC_URL=https://books.myhome.net
    LOG_LEVEL=INFO
    """
    rg = audit_env(parse_env_text(good))
    assert rg["score"] == 100 and not rg["findings"], rg
    print(f"SELF-TEST PASS: bad_rules={len(ids)}, good_score={rg['score']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Calibre-Web .env security auditor")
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
        print(f"Calibre-Web Security Score: {rep['score']}/100 ({rep['counts']})")
        for f in rep["findings"]:
            print(f"  [{f['severity']}] {f['id']} ({f['key']}): {f['message']}")
    return 0 if rep["counts"]["CRITICAL"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
