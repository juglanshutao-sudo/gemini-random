#!/usr/bin/env python3
"""Tautulli config.ini Security Auditor (P06 / gem93q8).

Offline static security auditor for self-hosted Tautulli (Plex monitoring) `config.ini`.
Uses Python standard library `configparser` with strict duplicate-key detection.
"""

from __future__ import annotations

import argparse
import configparser
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_CREDS = {
    "", "admin", "tautulli", "plexpy", "password", "123456", "root",
    "changeme", "change_me", "secret", "test", "default",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def _clean(val: str | None) -> str:
    if val is None:
        return ""
    s = val.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        return s[1:-1].strip()
    return s


def _as_bool(val: str | None, default: bool = False) -> bool:
    s = _clean(val).lower()
    if s in ("1", "true", "yes", "on"):
        return True
    if s in ("0", "false", "no", "off"):
        return False
    return default


def _scan_ini_duplicates(text: str) -> tuple[list[str], list[str]]:
    dup_sections: list[str] = []
    dup_options: list[str] = []
    seen_sections: set[str] = set()
    seen_opts: dict[str, set[str]] = {}
    cur_sec: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and "]" in line:
            sec = line[1:line.index("]")].strip()
            if sec in seen_sections and sec not in dup_sections:
                dup_sections.append(sec)
            seen_sections.add(sec)
            seen_opts.setdefault(sec, set())
            cur_sec = sec
            continue
        if cur_sec is not None and ("=" in line or ":" in line):
            sep = "=" if "=" in line and (":" not in line or line.index("=") < line.index(":")) else ":"
            opt = line.split(sep, 1)[0].strip().lower()
            if opt:
                fq = f"{cur_sec}.{opt}"
                if opt in seen_opts[cur_sec] and fq not in dup_options:
                    dup_options.append(fq)
                seen_opts[cur_sec].add(opt)
    return dup_sections, dup_options


def audit_config(text: str) -> dict[str, Any]:
    findings: list[Finding] = []
    dup_secs, dup_opts = _scan_ini_duplicates(text)
    for sec in dup_secs:
        findings.append(Finding(
            "TAU-DUP", "MEDIUM", f"[{sec}]",
            f"Duplicate INI section '[{sec}]' (ambiguous precedence).",
            "Merge or remove duplicate sections in config.ini."
        ))
    for fq in dup_opts:
        findings.append(Finding(
            "TAU-DUP", "MEDIUM", fq,
            f"Duplicate INI key '{fq}' (ambiguous precedence).",
            "Remove duplicate options from config.ini."
        ))
    cp = configparser.ConfigParser(interpolation=None, strict=False, inline_comment_prefixes=("#", ";"))
    try:
        cp.read_string(text)
    except configparser.Error as exc:
        findings.append(Finding("TAU-00", "CRITICAL", "<parser>", f"Malformed config.ini: {exc}", "Fix INI syntax."))
        return _summarize(findings)

    gen = cp["General"] if "General" in cp else {}
    pms = cp["PMS"] if "PMS" in cp else {}

    def g(section: Any, key: str, default: str = "") -> str:
        return _clean(section.get(key, default)) if section else default

    # TAU-01: Web UI authentication
    http_user = g(gen, "http_username")
    http_pass = g(gen, "http_password")
    if not http_user or not http_pass:
        findings.append(Finding(
            "TAU-01", "CRITICAL", "General.http_username/http_password",
            "Web UI authentication is disabled (http_username or http_password is empty).",
            "Configure a strong http_username and http_password in Tautulli Settings -> Web Interface."
        ))
    elif http_pass.lower() in WEAK_CREDS or (not _as_bool(g(gen, "http_hashed_password")) and len(http_pass) < 12):
        findings.append(Finding(
            "TAU-01", "CRITICAL", "General.http_password",
            "Web UI http_password is a weak/default value or shorter than 12 characters.",
            "Set a strong unique password (>=16 chars) and enable password hashing."
        ))
    elif _as_bool(g(gen, "http_hashed_password")) and not (
        http_pass.startswith(("$2a$", "$2b$", "$2y$", "pbkdf2:", "scrypt:", "sha256$", "$5$", "$6$"))
        or re.fullmatch(r"[0-9a-fA-F]{32,}", http_pass)
    ):
        findings.append(Finding(
            "TAU-01", "HIGH", "General.http_password",
            "http_hashed_password=1 is set, but http_password does not match a recognized password hash format.",
            "Re-save the password via Tautulli Settings -> Web Interface so a valid bcrypt/pbkdf2/hex hash is stored."
        ))

    # TAU-02: API key exposure/strength
    api_enabled = _as_bool(g(gen, "api_enabled", "0"))
    api_key = g(gen, "api_key")
    if api_enabled:
        if not api_key or api_key.lower() in WEAK_CREDS or len(api_key) < 32 or not re.fullmatch(r"[0-9a-fA-F]{32,}", api_key):
            findings.append(Finding(
                "TAU-02", "CRITICAL", "General.api_key",
                "API is enabled with a missing, weak, or non-32-char hex api_key.",
                "Regenerate a 32-character hex API key in Tautulli Settings -> Web Interface -> API."
            ))

    # TAU-03: PMS token & SSL
    pms_token = g(pms, "pms_token")
    pms_ssl = _as_bool(g(pms, "pms_ssl", "0"))
    if not pms_token or pms_token.lower() in WEAK_CREDS:
        findings.append(Finding(
            "TAU-03", "HIGH", "PMS.pms_token",
            "PMS.pms_token is missing or placeholder.",
            "Authenticate Tautulli with your Plex account to store a valid X-Plex-Token."
        ))
    if not pms_ssl:
        findings.append(Finding(
            "TAU-03", "CRITICAL", "PMS.pms_ssl",
            "PMS.pms_ssl is 0; Plex API requests and X-Plex-Token are transmitted over plaintext HTTP.",
            "Enable `pms_ssl = 1` in [PMS] to encrypt communication with Plex Media Server."
        ))

    # TAU-04: Public bind without HTTPS
    http_host = g(gen, "http_host", "0.0.0.0")
    enable_https = _as_bool(g(gen, "enable_https", "0"))
    http_proxy = _as_bool(g(gen, "http_proxy", "0"))
    if http_host in ("0.0.0.0", "::", "*") and not enable_https:
        findings.append(Finding(
            "TAU-04", "HIGH", "General.http_host/enable_https",
            f"Tautulli binds to '{http_host}' with enable_https = 0 (unencrypted web UI exposed on all interfaces).",
            "Bind http_host = 127.0.0.1 behind a TLS reverse proxy, or enable_https = 1."
        ))

    # TAU-05: Guest access
    if _as_bool(g(gen, "allow_guest_access", "0")):
        findings.append(Finding(
            "TAU-05", "HIGH", "General.allow_guest_access",
            "allow_guest_access is enabled, allowing Plex users to log in and inspect watch history/activity.",
            "Set `allow_guest_access = 0` unless guest access is explicitly required and scoped."
        ))

    # TAU-06: HTTPS cert/key & TLS version
    if enable_https:
        if not g(gen, "https_cert") or not g(gen, "https_key"):
            findings.append(Finding(
                "TAU-06", "HIGH", "General.https_cert/https_key",
                "enable_https = 1 but https_cert or https_key path is empty.",
                "Specify valid PEM certificate and private key paths for https_cert and https_key."
            ))
        min_tls = g(gen, "https_min_tls_version", "TLSv1_2")
        if min_tls.lower() in ("sslv2", "sslv3", "tlsv1", "tlsv1_0", "tlsv1_1"):
            findings.append(Finding(
                "TAU-06", "HIGH", "General.https_min_tls_version",
                f"Deprecated minimum TLS protocol configured: {min_tls}.",
                "Set `https_min_tls_version = TLSv1_2` (or TLSv1_3)."
            ))

    # TAU-07: Outgoing TLS verification disabled
    if not _as_bool(g(gen, "verify_ssl_cert", "1"), default=True):
        findings.append(Finding(
            "TAU-07", "HIGH", "General.verify_ssl_cert",
            "verify_ssl_cert = 0 disables TLS certificate verification for outgoing Plex/webhook connections (MITM risk).",
            "Set `verify_ssl_cert = 1`."
        ))

    # TAU-08: Reverse proxy spoofing
    if http_proxy and http_host in ("0.0.0.0", "::", "*"):
        findings.append(Finding(
            "TAU-08", "MEDIUM", "General.http_proxy",
            "http_proxy = 1 while http_host is publicly bound (0.0.0.0), enabling X-Forwarded-For spoofing if directly reachable.",
            "Restrict http_host = 127.0.0.1 or firewall port 8181 to the reverse proxy only."
        ))

    # TAU-09: Raw SQL via API
    if _as_bool(g(gen, "api_sql", "0")):
        findings.append(Finding(
            "TAU-09", "MEDIUM", "General.api_sql",
            "api_sql = 1 allows arbitrary SQL queries via the Tautulli HTTP API.",
            "Set `api_sql = 0` unless strictly required for automated maintenance."
        ))

    # TAU-10: Plaintext stored password
    if http_pass and not _as_bool(g(gen, "http_hashed_password", "0")):
        findings.append(Finding(
            "TAU-10", "MEDIUM", "General.http_hashed_password",
            "http_hashed_password = 0 stores the Web UI password in plaintext inside config.ini.",
            "Enable `http_hashed_password = 1` so Tautulli hashes the stored password."
        ))

    # TAU-11: Update check disabled
    if not _as_bool(g(gen, "check_github", "1"), default=True):
        findings.append(Finding(
            "TAU-11", "LOW", "General.check_github",
            "check_github = 0 disables security update checks.",
            "Set `check_github = 1` to stay alerted to security releases."
        ))

    # TAU-12: Referer leak via anon_redirect
    if not g(gen, "anon_redirect"):
        findings.append(Finding(
            "TAU-12", "LOW", "General.anon_redirect",
            "anon_redirect is empty; clicking external links may leak your private Tautulli URL via Referer headers.",
            "Configure `anon_redirect` (or ensure Referrer-Policy: no-referrer on your reverse proxy)."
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
    insecure_ini = """
[General]
http_host = 0.0.0.0
http_port = 8181
http_username = admin
http_password = tautulli
http_hashed_password = 0
enable_https = 0
http_proxy = 1
allow_guest_access = 1
api_enabled = 1
api_key = 12345
api_sql = 1
verify_ssl_cert = 0
check_github = 0
anon_redirect = ""

[PMS]
pms_ssl = 0
pms_token = ""
"""
    r_bad = audit_config(insecure_ini)
    bad_ids = {f["rule_id"] for f in r_bad["findings"]}
    expected_bad = {"TAU-01", "TAU-02", "TAU-03", "TAU-04", "TAU-05", "TAU-07", "TAU-08", "TAU-09", "TAU-10", "TAU-11", "TAU-12"}
    assert expected_bad.issubset(bad_ids), f"Missing: {expected_bad - bad_ids}"
    assert r_bad["score"] == 0 and r_bad["grade"] == "F"

    hardened_ini = """
[General]
http_host = 127.0.0.1
http_port = 8181
http_username = media_ops
http_password = "$2b$12$9xK3mQ7pL4zR8nT1vW2yBeF4gH6jK8lM0nP2qR4sT6uV8wX0yZ2"
http_hashed_password = 1
enable_https = 1
https_cert = /etc/tautulli/fullchain.pem
https_key = /etc/tautulli/privkey.pem
https_min_tls_version = TLSv1_2
http_proxy = 1
allow_guest_access = 0
api_enabled = 1
api_key = a1b2c3d4e5f60718293a4b5c6d7e8f90
api_sql = 0
verify_ssl_cert = 1
check_github = 1
anon_redirect = https://href.li/?

[PMS]
pms_ssl = 1
pms_token = X9kLm2PqR7tVw4Yz8AbC
"""
    r_good = audit_config(hardened_ini)
    assert r_good["score"] == 100 and r_good["grade"] == "A", f"Unexpected findings: {r_good['findings']}"

    # Duplicate key + weak TLS version test
    dup_ini = """
[General]
http_host = 127.0.0.1
http_username = ops
http_password = "$2b$12$hashedvalueplaceholder1234567890"
http_hashed_password = 1
enable_https = 1
https_cert = /cert.pem
https_key = /key.pem
https_min_tls_version = TLSv1
https_min_tls_version = TLSv1_1
verify_ssl_cert = 1
check_github = 1
anon_redirect = https://href.li/?
[PMS]
pms_ssl = 1
pms_token = validTokenValue12345
"""
    r_dup = audit_config(dup_ini)
    dup_ids = {f["rule_id"] for f in r_dup["findings"]}
    assert "TAU-DUP" in dup_ids and "TAU-06" in dup_ids

    # Malformed INI
    r_mal = audit_config("not_a_section_line_without_equals")
    assert any(f["rule_id"] == "TAU-00" for f in r_mal["findings"])

    print(f"SELF-TEST PASS: insecure_score={r_bad['score']} ({len(r_bad['findings'])} findings), hardened_score={r_good['score']}, dup_detected=True, malformed_caught=True")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Tautulli config.ini Security Auditor")
    ap.add_argument("config", nargs="?", help="Path to Tautulli config.ini")
    ap.add_argument("--json", action="store_true", help="Output report as JSON")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if CRITICAL or HIGH findings exist")
    ap.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.config:
        ap.error("Provide a config.ini path or use --self-test")

    text = Path(args.config).read_text(encoding="utf-8")
    report = audit_config(text)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Tautulli Security Audit | Score: {report['score']}/100 (Grade {report['grade']})")
        print(f"Counts: {report['counts']}")
        for f in report["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
            print(f"      Fix: {f['remediation']}")
    if args.strict and (report["counts"]["CRITICAL"] > 0 or report["counts"]["HIGH"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
