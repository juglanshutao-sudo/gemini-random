#!/usr/bin/env python3
"""Mattermost config.json Security Auditor (zero third-party dependencies)."""
from __future__ import annotations
import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {
    "", "changeme", "secret", "password", "mattermost", "mostest",
    "123456", "admin", "default", "replace_me", "your_secret_here",
}


def is_loopback(url_or_host: str) -> bool:
    s = url_or_host.strip()
    if not s:
        return False
    host = (urlparse(s if "://" in s else f"http://{s}").hostname or "").lower()
    if host in LOOPBACK_HOSTS:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def load_json_with_duplicates(raw: str) -> tuple[dict[str, Any], list[tuple[str, Any]]]:
    """Parse JSON while recording every duplicate key occurrence."""
    dup_events: list[tuple[str, Any]] = []

    def hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k, v in pairs:
            if k in out:
                dup_events.append((k, out[k]))
                dup_events.append((k, v))
            out[k] = v
        return out

    data = json.loads(raw, object_pairs_hook=hook)
    if not isinstance(data, dict):
        raise ValueError("Top-level Mattermost config.json must be a JSON object.")
    return data, dup_events


def _finding(rule_id: str, severity: str, path: str, message: str, remediation: str) -> dict[str, str]:
    return {
        "rule_id": rule_id,
        "severity": severity,
        "path": path,
        "message": message,
        "remediation": remediation,
    }


def _check_secret_value(val: Any) -> bool:
    if not isinstance(val, str):
        return True
    s = val.strip()
    if s.lower() in WEAK_SECRETS or len(s) < 16:
        return True
    return False


def audit_config(raw: str) -> dict[str, Any]:
    data, dup_events = load_json_with_duplicates(raw)
    findings: list[dict[str, str]] = []

    _sec = lambda k: data.get(k) if isinstance(data.get(k), dict) else {}
    svc = _sec("ServiceSettings")
    sql = _sec("SqlSettings")
    team = _sec("TeamSettings")
    email = _sec("EmailSettings")
    pwd = _sec("PasswordSettings")
    log = _sec("LogSettings")

    conn_sec = str(svc.get("ConnectionSecurity", "")).upper()
    site_url = str(svc.get("SiteURL", "")).strip()
    if conn_sec != "TLS":
        findings.append(_finding(
            "MM-001", "CRITICAL", "ServiceSettings.ConnectionSecurity",
            f"ConnectionSecurity is '{conn_sec or '(empty)'}', not 'TLS'.",
            "Set ServiceSettings.ConnectionSecurity to 'TLS' or terminate TLS on a trusted reverse proxy with HTTPS SiteURL.",
        ))
    if site_url.lower().startswith("http://") and not is_loopback(site_url):
        findings.append(_finding(
            "MM-001", "CRITICAL", "ServiceSettings.SiteURL",
            f"SiteURL '{site_url}' uses plaintext HTTP on a non-loopback host.",
            "Change SiteURL to https:// to protect session cookies and OAuth redirects.",
        ))

    ds = str(sql.get("DataSource", ""))
    if ds:
        m_uri = re.search(r"://[^:/\s]+:([^@/\s]+)@", ds)
        m_mysql = re.match(r"^[^:/\s]+:([^@/\s]+)@tcp\(", ds)
        pw_match = m_uri or m_mysql
        if pw_match:
            pw_val = pw_match.group(1)
            if not (pw_val.startswith("${") and pw_val.endswith("}")):
                findings.append(_finding(
                    "MM-002", "CRITICAL", "SqlSettings.DataSource",
                    "Database connection string contains a hardcoded plaintext password.",
                    "Inject SqlSettings.DataSource via MM_SQLSETTINGS_DATASOURCE environment variable or secrets manager.",
                ))
    if _check_secret_value(sql.get("AtRestEncryptKey", "")):
        findings.append(_finding(
            "MM-002", "CRITICAL", "SqlSettings.AtRestEncryptKey",
            "SqlSettings.AtRestEncryptKey is empty, weak, or shorter than 16 characters.",
            "Set a 32-character cryptographically random AtRestEncryptKey.",
        ))
    for key in ("PublicLinkSalt", "InviteSalt", "PasswordResetSalt"):
        if key in email and _check_secret_value(email.get(key, "")):
            findings.append(_finding(
                "MM-002", "HIGH", f"EmailSettings.{key}",
                f"EmailSettings.{key} is empty or weak.",
                f"Generate a 32-character random value for EmailSettings.{key}.",
            ))

    seen_dup_keys: set[str] = set()
    for dk, _ in dup_events:
        if dk not in seen_dup_keys:
            seen_dup_keys.add(dk)
            findings.append(_finding(
                "MM-002", "HIGH", f"duplicate:{dk}",
                f"Duplicate JSON key '{dk}' detected; earlier occurrence may hide credentials or insecure settings.",
                "Remove duplicate keys from config.json so every setting has a single authoritative value.",
            ))

    listen = str(svc.get("ListenAddress", "")).strip()
    if (listen.startswith(":") or listen.startswith("0.0.0.0:") or listen.startswith("[::]:")) and conn_sec != "TLS":
        findings.append(_finding(
            "MM-003", "HIGH", "ServiceSettings.ListenAddress",
            f"ListenAddress '{listen}' binds all network interfaces without native TLS.",
            "Bind to 127.0.0.1:8065 behind a TLS reverse proxy, or enable ConnectionSecurity='TLS'.",
        ))
    if str(svc.get("AllowCorsFrom", "")).strip() == "*":
        findings.append(_finding(
            "MM-003", "HIGH", "ServiceSettings.AllowCorsFrom",
            "AllowCorsFrom is set to wildcard '*', permitting any origin to send cross-origin requests.",
            "Restrict AllowCorsFrom to explicit trusted origins or leave it empty.",
        ))

    if svc.get("EnableDeveloper") is True:
        findings.append(_finding(
            "MM-004", "HIGH", "ServiceSettings.EnableDeveloper",
            "EnableDeveloper is true in config.json.",
            "Set ServiceSettings.EnableDeveloper to false in production.",
        ))
    if svc.get("EnableTesting") is True:
        findings.append(_finding(
            "MM-004", "HIGH", "ServiceSettings.EnableTesting",
            "EnableTesting is true, exposing test endpoints.",
            "Set ServiceSettings.EnableTesting to false in production.",
        ))
    if svc.get("EnableSecurityFixAlert") is False:
        findings.append(_finding(
            "MM-004", "MEDIUM", "ServiceSettings.EnableSecurityFixAlert",
            "EnableSecurityFixAlert is disabled.",
            "Set EnableSecurityFixAlert to true so administrators receive critical CVE notices.",
        ))

    if team.get("EnableOpenServer") is True:
        findings.append(_finding(
            "MM-005", "HIGH", "TeamSettings.EnableOpenServer",
            "EnableOpenServer is true, allowing uninvited users to self-register.",
            "Set TeamSettings.EnableOpenServer to false and enforce invite-only or SSO onboarding.",
        ))
    if email.get("RequireEmailVerification") is False:
        findings.append(_finding(
            "MM-005", "HIGH", "EmailSettings.RequireEmailVerification",
            "RequireEmailVerification is false.",
            "Set EmailSettings.RequireEmailVerification to true.",
        ))

    min_len = pwd.get("MinimumLength", 8)
    if isinstance(min_len, int) and not isinstance(min_len, bool) and min_len < 10:
        findings.append(_finding(
            "MM-006", "MEDIUM", "PasswordSettings.MinimumLength",
            f"Password MinimumLength is {min_len} (< 10).",
            "Increase PasswordSettings.MinimumLength to at least 12.",
        ))
    if svc.get("EnableInsecureOutgoingConnections") is True:
        findings.append(_finding(
            "MM-006", "HIGH", "ServiceSettings.EnableInsecureOutgoingConnections",
            "EnableInsecureOutgoingConnections is true, skipping TLS certificate verification for webhooks/integrations.",
            "Set ServiceSettings.EnableInsecureOutgoingConnections to false.",
        ))

    for lk in ("ConsoleLevel", "FileLevel"):
        if str(log.get(lk, "")).upper() == "DEBUG":
            findings.append(_finding(
                "MM-007", "MEDIUM", f"LogSettings.{lk}",
                f"LogSettings.{lk} is DEBUG, risking sensitive token/message leakage into logs.",
                f"Set LogSettings.{lk} to INFO or WARN in production.",
            ))
    if svc.get("EnableLocalMode") is True:
        findings.append(_finding(
            "MM-007", "MEDIUM", "ServiceSettings.EnableLocalMode",
            "EnableLocalMode is true, allowing passwordless local socket administration.",
            "Disable EnableLocalMode unless required, and lock down LocalModeSocketLocation permissions.",
        ))

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - counts["CRITICAL"] * 25 - counts["HIGH"] * 12 - counts["MEDIUM"] * 6 - counts["LOW"] * 2)
    return {"score": score, "counts": counts, "findings": findings}


VULN_SAMPLE = json.dumps({
    "ServiceSettings": {
        "SiteURL": "http://chat.corp.example.com",
        "ListenAddress": ":8065",
        "ConnectionSecurity": "",
        "AllowCorsFrom": "*",
        "EnableDeveloper": True,
        "EnableTesting": True,
        "EnableSecurityFixAlert": False,
        "EnableInsecureOutgoingConnections": True,
        "EnableLocalMode": True,
    },
    "SqlSettings": {
        "DataSource": "postgres://mmuser:mostest@db.internal:5432/mattermost?sslmode=disable",
        "AtRestEncryptKey": "short",
    },
    "TeamSettings": {"EnableOpenServer": True},
    "EmailSettings": {"RequireEmailVerification": False, "InviteSalt": "changeme"},
    "PasswordSettings": {"MinimumLength": 6},
    "LogSettings": {"ConsoleLevel": "DEBUG", "FileLevel": "INFO"},
}, indent=2)

HARDENED_SAMPLE = json.dumps({
    "ServiceSettings": {
        "SiteURL": "https://chat.corp.example.com",
        "ListenAddress": "127.0.0.1:8065",
        "ConnectionSecurity": "TLS",
        "AllowCorsFrom": "https://portal.corp.example.com",
        "EnableDeveloper": False,
        "EnableTesting": False,
        "EnableSecurityFixAlert": True,
        "EnableInsecureOutgoingConnections": False,
        "EnableLocalMode": False,
    },
    "SqlSettings": {
        "DataSource": "postgres://mmuser:${MM_DB_PASSWORD}@db.internal:5432/mattermost?sslmode=verify-full",
        "AtRestEncryptKey": "a9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4",
    },
    "TeamSettings": {"EnableOpenServer": False},
    "EmailSettings": {
        "RequireEmailVerification": True,
        "InviteSalt": "91a2b3c4d5e6f708192a3b4c5d6e7f80",
    },
    "PasswordSettings": {"MinimumLength": 14},
    "LogSettings": {"ConsoleLevel": "INFO", "FileLevel": "WARN"},
}, indent=2)


def run_self_test() -> None:
    r_vuln = audit_config(VULN_SAMPLE)
    assert r_vuln["counts"]["CRITICAL"] >= 3, r_vuln
    assert r_vuln["counts"]["HIGH"] >= 5, r_vuln
    assert r_vuln["score"] == 0, r_vuln

    r_hard = audit_config(HARDENED_SAMPLE)
    assert len(r_hard["findings"]) == 0, r_hard
    assert r_hard["score"] == 100, r_hard

    dup_json = '{"ServiceSettings":{"ConnectionSecurity":"TLS","SiteURL":"https://a.example"},"SqlSettings":{"AtRestEncryptKey":"weak","AtRestEncryptKey":"a9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4"}}'
    r_dup = audit_config(dup_json)
    assert any(f["path"] == "duplicate:AtRestEncryptKey" for f in r_dup["findings"]), r_dup

    lb_json = json.dumps({
        "ServiceSettings": {"SiteURL": "http://localhost:8065", "ConnectionSecurity": "TLS"},
        "SqlSettings": {"AtRestEncryptKey": "a9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4"},
    })
    r_lb = audit_config(lb_json)
    assert not any(f["path"] == "ServiceSettings.SiteURL" for f in r_lb["findings"]), r_lb
    print("[PASS] Mattermost config.json auditor self-test (4/4 assertions)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit Mattermost config.json for security misconfigurations.")
    ap.add_argument("config", nargs="?", help="Path to config.json")
    ap.add_argument("--json", action="store_true", help="Emit JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.config:
        ap.error("Provide path to config.json or --self-test")
    res = audit_config(Path(args.config).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Mattermost Security Score: {res['score']}/100 | Counts: {res['counts']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['path']}): {f['message']}")
    sys.exit(1 if res["counts"]["CRITICAL"] > 0 else 0)


if __name__ == "__main__":
    main()
