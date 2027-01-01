#!/usr/bin/env python3
"""Tiny Tiny RSS (TT-RSS) .env Security Auditor (P10 / gem93q8).

Offline static security auditor for self-hosted Tiny Tiny RSS Docker `.env` files.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_PASSWORDS = {
    "", "password", "ttrss", "postgres", "admin", "root", "changeme",
    "change_me", "123456", "secret", "example", "default",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def parse_env(text: str) -> tuple[dict[str, str], list[str], list[str]]:
    env: dict[str, str] = {}
    dups: list[str] = []
    errors: list[str] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
        if not m:
            errors.append(f"Line {lineno}: cannot parse '{raw[:40]}'")
            continue
        k, rest = m.group(1), m.group(2).strip()
        if rest and rest[0] in ("'", '"'):
            q = rest[0]
            out: list[str] = []
            esc = False
            closed = False
            close_idx = -1
            esc_map = {"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\", "$": "$"}
            for i_ch, ch in enumerate(rest[1:], start=1):
                if esc:
                    out.append(esc_map.get(ch, ch))
                    esc = False
                elif ch == "\\" and q == '"':
                    esc = True
                elif ch == q:
                    closed = True
                    close_idx = i_ch
                    break
                else:
                    out.append(ch)
            if not closed:
                errors.append(f"Line {lineno}: unclosed quote for key '{k}'")
                val = rest
            else:
                trailing = rest[close_idx + 1:].strip()
                if trailing and not trailing.startswith("#"):
                    errors.append(f"Line {lineno}: unexpected trailing characters after closing quote for '{k}'")
                val = "".join(out)
        else:
            val = re.split(r"\s+#", rest, maxsplit=1)[0].strip()
        if k in env:
            dups.append(k)
        env[k] = val
    return env, dups, errors


def _is_true(val: str) -> bool:
    return val.strip().lower() in ("1", "true", "yes", "on")


def audit_env(text: str) -> dict[str, Any]:
    env, dups, parse_errors = parse_env(text)
    findings: list[Finding] = []

    if parse_errors:
        findings.append(Finding(
            "TTRSS-00", "MEDIUM", "<parser>",
            f"Malformed .env line(s): {'; '.join(parse_errors[:3])}",
            "Fix .env syntax to valid KEY=VALUE pairs."
        ))
    if dups:
        findings.append(Finding(
            "TTRSS-DUP", "MEDIUM", ",".join(sorted(set(dups))),
            f"Duplicate keys detected ({', '.join(sorted(set(dups)))}); later entries silently override earlier ones.",
            "Remove duplicate keys from .env."
        ))

    # TTRSS-01: Database password
    db_pass = env.get("TTRSS_DB_PASS") or env.get("POSTGRES_PASSWORD") or ""
    if db_pass.lower() in WEAK_PASSWORDS or len(db_pass) < 12:
        findings.append(Finding(
            "TTRSS-01", "CRITICAL", "TTRSS_DB_PASS",
            "Database password (TTRSS_DB_PASS) is missing, default ('password'), or shorter than 12 characters.",
            "Generate a strong random PostgreSQL password (>=16 chars) for TTRSS_DB_PASS."
        ))

    # TTRSS-02: Hardcoded/weak ADMIN_USER_PASS
    admin_pass = env.get("ADMIN_USER_PASS", "")
    if admin_pass:
        if admin_pass.lower() in WEAK_PASSWORDS or len(admin_pass) < 12:
            findings.append(Finding(
                "TTRSS-02", "CRITICAL", "ADMIN_USER_PASS",
                "ADMIN_USER_PASS is set to a weak/default password (e.g. 'password').",
                "Remove ADMIN_USER_PASS after first login or set a strong >=16 char password."
            ))
        else:
            findings.append(Finding(
                "TTRSS-02", "LOW", "ADMIN_USER_PASS",
                "ADMIN_USER_PASS is persisted in .env; official docs recommend unsetting it after initial provisioning.",
                "Unset ADMIN_USER_PASS once the admin password is set in PostgreSQL."
            ))

    # TTRSS-03: TTRSS_SELF_URL_PATH
    self_url = env.get("TTRSS_SELF_URL_PATH", "")
    if not self_url:
        findings.append(Finding(
            "TTRSS-03", "HIGH", "TTRSS_SELF_URL_PATH",
            "TTRSS_SELF_URL_PATH is unset.",
            "Set `TTRSS_SELF_URL_PATH=https://rss.example.com/tt-rss`."
        ))
    else:
        try:
            u = urlparse(self_url)
            if u.scheme != "https" or not u.hostname or u.hostname in ("localhost", "127.0.0.1", "::1"):
                findings.append(Finding(
                    "TTRSS-03", "HIGH", "TTRSS_SELF_URL_PATH",
                    f"TTRSS_SELF_URL_PATH ('{self_url}') uses non-HTTPS or localhost.",
                    "Serve TT-RSS over HTTPS on your public FQDN and update TTRSS_SELF_URL_PATH."
                ))
        except ValueError:
            findings.append(Finding(
                "TTRSS-03", "HIGH", "TTRSS_SELF_URL_PATH",
                f"TTRSS_SELF_URL_PATH ('{self_url}') is not a valid URL.",
                "Set a valid HTTPS URL for TTRSS_SELF_URL_PATH."
            ))

    # TTRSS-04: HTTP_PORT binding
    http_port = env.get("HTTP_PORT", "127.0.0.1:8280").strip()
    if http_port.startswith(("0.0.0.0:", "*:", "[::]:", ":::")) or re.fullmatch(r":?\d+", http_port):
        findings.append(Finding(
            "TTRSS-04", "HIGH", "HTTP_PORT",
            f"HTTP_PORT='{http_port}' binds unencrypted TT-RSS web container on all interfaces.",
            "Bind `HTTP_PORT=127.0.0.1:8280` behind a TLS-terminating reverse proxy."
        ))

    # TTRSS-05: SINGLE_USER_MODE
    single_user = _is_true(env.get("TTRSS_SINGLE_USER_MODE", "false"))
    if single_user:
        findings.append(Finding(
            "TTRSS-05", "HIGH", "TTRSS_SINGLE_USER_MODE",
            "TTRSS_SINGLE_USER_MODE=true disables authentication completely (unauthenticated access if reachable).",
            "Set `TTRSS_SINGLE_USER_MODE=false` unless strictly isolated behind external SSO/VPN."
        ))

    # TTRSS-06: AUTH_AUTO_CREATE without external auth plugin
    plugins = [p.strip() for p in env.get("TTRSS_PLUGINS", "auth_internal").split(",") if p.strip()]
    if _is_true(env.get("TTRSS_AUTH_AUTO_CREATE", "false")) and not any(
        p in plugins for p in ("auth_remote", "auth_ldap", "auth_oidc")
    ):
        findings.append(Finding(
            "TTRSS-06", "HIGH", "TTRSS_AUTH_AUTO_CREATE",
            "TTRSS_AUTH_AUTO_CREATE=true is enabled without an external auth plugin (auth_remote/auth_ldap).",
            "Disable `TTRSS_AUTH_AUTO_CREATE=false` when using auth_internal."
        ))

    # TTRSS-07: SSRF / insecure downloads
    ssrf_keys = [
        k for k in ("TTRSS_ALLOW_INSECURE_DOWNLOADS", "TTRSS_DISABLE_SSRF_PROTECTION")
        if _is_true(env.get(k, "false"))
    ]
    if ssrf_keys:
        findings.append(Finding(
            "TTRSS-07", "HIGH", ",".join(ssrf_keys),
            f"Insecure feed downloads or disabled SSRF protection ({', '.join(ssrf_keys)}) exposes internal network/metadata endpoints.",
            "Disable TTRSS_ALLOW_INSECURE_DOWNLOADS and keep TTRSS_DISABLE_SSRF_PROTECTION=false."
        ))

    # TTRSS-08: Session cookie lifetime
    sess_life = env.get("TTRSS_SESSION_COOKIE_LIFETIME", "").strip()
    if sess_life:
        if not re.fullmatch(r"\d+", sess_life):
            findings.append(Finding(
                "TTRSS-08", "MEDIUM", "TTRSS_SESSION_COOKIE_LIFETIME",
                f"TTRSS_SESSION_COOKIE_LIFETIME ('{sess_life}') is not a non-negative integer.",
                "Set an integer lifetime in seconds (e.g. 86400 or 604800)."
            ))
        elif int(sess_life) > 2592000:
            findings.append(Finding(
                "TTRSS-08", "MEDIUM", "TTRSS_SESSION_COOKIE_LIFETIME",
                f"TTRSS_SESSION_COOKIE_LIFETIME ({sess_life}s) exceeds 30 days.",
                "Reduce session lifetime to <= 2592000s (30 days) or 86400s."
            ))

    # TTRSS-09: OWNER_UID=0 (root)
    if env.get("OWNER_UID", "").strip() == "0" or env.get("OWNER_GID", "").strip() == "0":
        findings.append(Finding(
            "TTRSS-09", "MEDIUM", "OWNER_UID/OWNER_GID",
            "Container processes configured to run with UID/GID 0 (root).",
            "Set non-root OWNER_UID/OWNER_GID (e.g. 1000)."
        ))

    # TTRSS-10: Missing auth plugin
    if not single_user and not any(p.startswith("auth_") for p in plugins):
        findings.append(Finding(
            "TTRSS-10", "MEDIUM", "TTRSS_PLUGINS",
            "No `auth_*` plugin found in TTRSS_PLUGINS.",
            "Include `auth_internal` (or your SSO auth plugin) in TTRSS_PLUGINS."
        ))

    # TTRSS-11: FEED_CRYPT_KEY
    crypt_key = env.get("TTRSS_FEED_CRYPT_KEY", "")
    if not crypt_key or len(crypt_key) < 24:
        findings.append(Finding(
            "TTRSS-11", "LOW", "TTRSS_FEED_CRYPT_KEY",
            "TTRSS_FEED_CRYPT_KEY is unset or <24 chars; password-protected RSS feed credentials are not encrypted at rest.",
            "Set a random 24+ char `TTRSS_FEED_CRYPT_KEY`."
        ))

    # TTRSS-12: Update checks disabled
    if env.get("TTRSS_CHECK_FOR_UPDATES", "true").strip().lower() in ("0", "false", "no", "off"):
        findings.append(Finding(
            "TTRSS-12", "LOW", "TTRSS_CHECK_FOR_UPDATES",
            "TTRSS_CHECK_FOR_UPDATES is disabled.",
            "Keep `TTRSS_CHECK_FOR_UPDATES=true` to receive security update notices."
        ))

    return _summarize(findings)


def _summarize(findings: list[Finding]) -> dict[str, Any]:
    penalty = sum(SEVERITY_PENALTY.get(f.severity, 5) for f in findings)
    score = max(0, 100 - penalty)
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 60 else "D" if score >= 40 else "F"
    counts = {lvl: sum(1 for f in findings if f.severity == lvl) for lvl in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    return {
        "score": score,
        "grade": grade,
        "counts": counts,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> int:
    insecure = """
TTRSS_DB_PASS=password
ADMIN_USER_PASS=admin
TTRSS_SELF_URL_PATH=http://localhost:8280/tt-rss
HTTP_PORT=0.0.0.0:8280
TTRSS_SINGLE_USER_MODE=true
TTRSS_AUTH_AUTO_CREATE=true
TTRSS_ALLOW_INSECURE_DOWNLOADS=true
TTRSS_SESSION_COOKIE_LIFETIME=9999999
OWNER_UID=0
TTRSS_PLUGINS=note
TTRSS_FEED_CRYPT_KEY=short
TTRSS_CHECK_FOR_UPDATES=false
"""
    r_bad = audit_env(insecure)
    bad_ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {"TTRSS-01", "TTRSS-02", "TTRSS-03", "TTRSS-04", "TTRSS-05", "TTRSS-06", "TTRSS-07", "TTRSS-08", "TTRSS-09", "TTRSS-11", "TTRSS-12"}
    assert expected.issubset(bad_ids), f"Missing: {expected - bad_ids}"
    assert r_bad["score"] == 0 and r_bad["grade"] == "F"

    hardened = """
export TTRSS_DB_PASS="P9!xK4#mQ8@rL2$zW7^nV1"
TTRSS_SELF_URL_PATH=https://rss.example.org/tt-rss
HTTP_PORT=127.0.0.1:8280
TTRSS_SINGLE_USER_MODE=false
TTRSS_AUTH_AUTO_CREATE=false
TTRSS_SESSION_COOKIE_LIFETIME=604800
OWNER_UID=1000
OWNER_GID=1000
TTRSS_PLUGINS=auth_internal,note
TTRSS_FEED_CRYPT_KEY="a1b2c3d4e5f60718293a4b5c6d7e8f90"
TTRSS_CHECK_FOR_UPDATES=true
"""
    r_good = audit_env(hardened)
    assert r_good["score"] == 100 and r_good["grade"] == "A", f"Unexpected findings: {r_good['findings']}"

    # Duplicate key + missing auth plugin when not single user
    r_edge = audit_env(hardened + "\nTTRSS_PLUGINS=note\n")
    edge_ids = {f["rule_id"] for f in r_edge["findings"]}
    assert "TTRSS-DUP" in edge_ids and "TTRSS-10" in edge_ids

    print(f"SELF-TEST PASS: insecure_score={r_bad['score']} ({len(r_bad['findings'])} findings), hardened_score={r_good['score']}, edge_caught=True")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Tiny Tiny RSS .env Security Auditor")
    ap.add_argument("env_file", nargs="?", help="Path to TT-RSS .env file")
    ap.add_argument("--json", action="store_true", help="Output report as JSON")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if CRITICAL or HIGH findings exist")
    ap.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.env_file:
        ap.error("Provide an .env path or use --self-test")

    text = Path(args.env_file).read_text(encoding="utf-8")
    report = audit_env(text)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"TT-RSS Security Audit | Score: {report['score']}/100 (Grade {report['grade']})")
        print(f"Counts: {report['counts']}")
        for f in report["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
            print(f"      Fix: {f['remediation']}")
    if args.strict and (report["counts"]["CRITICAL"] > 0 or report["counts"]["HIGH"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
