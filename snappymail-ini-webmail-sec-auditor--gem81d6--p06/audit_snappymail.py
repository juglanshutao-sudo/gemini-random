#!/usr/bin/env python3
"""Offline security auditor for SnappyMail application.ini (self-hosted PHP webmail)."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
from typing import Any, Dict, List

SEVERITY_WEIGHT = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 4}
WEAK_ADMIN_PASS = {"", "12345", "admin", "password", "snappymail", "changeme"}

def _parse_val(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        inner = s[1:-1]
        if s[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner
    # Strip trailing whitespace-preceded ; or # comments for unquoted values (preserves PDO DSN semicolons)
    for sep in (" ;", " #", "\t;", "\t#"):
        if sep in s:
            s = s.split(sep, 1)[0].strip()
    return s

def parse_ini_sections(text: str) -> Dict[str, Dict[str, str]]:
    data: Dict[str, Dict[str, str]] = {"__root__": {}}
    section = "__root__"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(";") or line.startswith("#"):
            continue
        m_sec = re.match(r"^\[([^\]]+)\]$", line)
        if m_sec:
            section = m_sec.group(1).strip().lower()
            data.setdefault(section, {})
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            data[section][k.strip().lower()] = _parse_val(v)
    return data

def _is_on(val: str | None, default: bool = False) -> bool:
    if val is None: return default
    low = val.strip().lower()
    if low in ("on", "true", "1", "yes"): return True
    if low in ("off", "false", "0", "no"): return False
    return default

def audit_snappymail_ini(text: str) -> Dict[str, Any]:
    ini = parse_ini_sections(text)
    findings: List[Dict[str, str]] = []
    total_keys = sum(len(v) for v in ini.values())
    if total_keys == 0:
        return {"score": 100, "grade": "A", "finding_count": 0, "findings": [], "parsed_keys": 0}

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    sec = ini.get("security", {})
    ssl = ini.get("ssl", {})
    logs = ini.get("logs", {})
    debug = ini.get("debug", {})
    contacts = ini.get("contacts", {})

    # 1. Admin panel exposed + weak/default password
    if _is_on(sec.get("allow_admin_panel"), False):
        pw = sec.get("admin_password", "")
        is_hashed = pw.startswith(("$2a$", "$2b$", "$2y$", "$argon2", "$6$"))
        if pw.lower() in WEAK_ADMIN_PASS or not is_hashed:
            add("SM-001", "CRITICAL", "security.admin_password",
                "Admin panel is enabled with a missing, default, or unhashed weak password.",
                "Set a bcrypt/Argon2 hashed strong admin_password or disable `allow_admin_panel = Off`.")
        admin_host = sec.get("allow_admin_panel_host", "")
        if not admin_host:
            add("SM-002", "MEDIUM", "security.allow_admin_panel_host",
                "Admin panel is enabled without restricting `allow_admin_panel_host`.",
                "Restrict `allow_admin_panel_host` to an internal management hostname or disable `allow_admin_panel`.")

    # 2. SSL certificate verification disabled
    if "verify_certificate" in ssl and not _is_on(ssl.get("verify_certificate"), True):
        add("SM-003", "CRITICAL", "ssl.verify_certificate",
            "TLS certificate verification for IMAP/SMTP upstream connections is disabled, enabling MitM credential theft.",
            "Set `verify_certificate = On` under `[ssl]`.")

    # 3. Self-signed certificates allowed
    if _is_on(ssl.get("allow_self_signed"), False):
        add("SM-004", "HIGH", "ssl.allow_self_signed",
            "Self-signed TLS certificates are accepted (`allow_self_signed = On`), bypassing CA trust validation.",
            "Set `allow_self_signed = Off` and configure `cafile` for private CAs.")

    # 4. Clickjacking protection (x_frame_options)
    xfo = sec.get("x_frame_options", "DENY").strip().upper()
    if xfo in ("", "NONE", "OFF", "ALLOWALL"):
        add("SM-005", "HIGH", "security.x_frame_options",
            f"Weak or disabled X-Frame-Options ('{xfo or 'empty'}') exposes webmail to clickjacking.",
            "Set `x_frame_options = \"DENY\"` or `\"SAMEORIGIN\"` under `[security]`.")

    # 5. Cookie SameSite
    samesite = sec.get("cookie_samesite", "Strict").strip().lower()
    if samesite == "none":
        add("SM-006", "HIGH", "security.cookie_samesite",
            "Session cookies use `cookie_samesite = None`, weakening CSRF protection.",
            "Set `cookie_samesite = \"Strict\"` or `\"Lax\"`.")

    # 6. Debug mode enabled in production
    if _is_on(debug.get("enable"), False):
        add("SM-007", "HIGH", "debug.enable",
            "Debug mode is enabled (`[debug] enable = On`), risking stack traces and sensitive header disclosure.",
            "Set `enable = Off` under `[debug]`.")

    # 7. Sensitive auth/password logging
    if _is_on(logs.get("write_on_error_only"), True) is False and _is_on(logs.get("enable"), False):
        level = int(logs.get("level", "3")) if logs.get("level", "3").isdigit() else 3
        if level >= 4:
            add("SM-008", "MEDIUM", "logs.level",
                f"Full debug logging (`logs.enable = On`, `level = {level}`) with `write_on_error_only = Off` may log IMAP/SMTP traffic.",
                "Set `logs.level = 3` and `write_on_error_only = On` in production.")

    # 8. Unauthenticated/unencrypted external PDO contacts DB
    if _is_on(contacts.get("enable"), False):
        dsn = contacts.get("pdo_dsn", "").lower()
        if "mysql:" in dsn or "pgsql:" in dsn:
            m_host = re.search(r"(?:^|[;:])host=([^;]+)", dsn)
            host_val = m_host.group(1).strip().strip("[]") if m_host else "localhost"
            is_remote = host_val not in ("", "localhost", "127.0.0.1", "::1")
            has_tls = bool(
                re.search(r"(?:^|;)sslmode=(require|verify-ca|verify-full)(?:;|$)", dsn)
                or re.search(r"(?:^|;)ssl=(1|true|on|required)(?:;|$)", dsn)
            )
            if is_remote and not has_tls:
                add("SM-009", "MEDIUM", "contacts.pdo_dsn",
                    "Remote SQL contacts DSN lacks explicit TLS parameters.",
                    "Append `sslmode=require` (PostgreSQL) or configure MySQL TLS options.")

    penalty = sum(SEVERITY_WEIGHT[f["severity"]] for f in findings)
    score = max(0, 100 - penalty)
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 55 else "D" if score >= 35 else "F"
    return {
        "score": score, "grade": grade,
        "finding_count": len(findings), "findings": findings,
        "parsed_keys": total_keys,
    }

def run_self_tests() -> None:
    hardened = """
[security]
allow_admin_panel = Off
admin_password = "$2y$12$abcdefghijklmnopqrstuv1234567890ABCDEFGHIJKLMNO"
x_frame_options = "DENY"
cookie_samesite = "Strict"

[ssl]
verify_certificate = On
allow_self_signed = Off

[debug]
enable = Off

[logs]
enable = On
level = 3
write_on_error_only = On
"""
    r_ok = audit_snappymail_ini(hardened)
    assert r_ok["finding_count"] == 0 and r_ok["score"] == 100, r_ok

    insecure = """
[security]
allow_admin_panel = On
admin_password = "12345"
x_frame_options = ""
cookie_samesite = "None"

[ssl]
verify_certificate = Off
allow_self_signed = On

[debug]
enable = On

[logs]
enable = On
level = 4
write_on_error_only = Off

[contacts]
enable = On
pdo_dsn = "pgsql:host=10.0.0.9;dbname=snappymail"
"""
    r_bad = audit_snappymail_ini(insecure)
    ids = {f["id"] for f in r_bad["findings"]}
    expected = {f"SM-00{i}" for i in range(1, 10)}
    assert ids == expected, f"Mismatch: {ids} vs {expected}"
    assert r_bad["grade"] == "F"
    assert audit_snappymail_ini("; comment\n")["finding_count"] == 0
    print(f"SNAPPYMAIL_AUDIT_PASS: hardened={r_ok['score']} insecure={r_bad['score']}({len(ids)} findings)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?")
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    if args.test or not args.config:
        run_self_tests()
    else:
        print(json.dumps(audit_snappymail_ini(Path(args.config).read_text(encoding="utf-8")), indent=2))
