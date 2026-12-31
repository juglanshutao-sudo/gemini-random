#!/usr/bin/env python3
"""Radicale CalDAV/CardDAV Server INI Config Security Auditor."""

import argparse
import configparser
import ipaddress
import json
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List


@dataclass
class Finding:
    rule_id: str
    severity: str
    section_key: str
    message: str
    remediation: str


def _parse_bool(val: str, default: bool = False) -> bool:
    s = str(val).strip().lower()
    if s in {"true", "1", "yes", "on"}:
        return True
    if s in {"false", "0", "no", "off"}:
        return False
    return default


def audit_radicale(cfg: configparser.ConfigParser) -> List[Finding]:
    findings: List[Finding] = []

    def get(sec: str, key: str, default: str = "") -> str:
        return cfg.get(sec, key, fallback=default).strip()

    auth_type = get("auth", "type", "none").lower()
    if auth_type == "none":
        findings.append(Finding(
            "RAD-001", "CRITICAL", "auth.type",
            "auth.type = none disables all authentication for CalDAV/CardDAV collections.",
            "Set auth.type = htpasswd (with bcrypt) or http_x_remote_user behind an authenticated proxy."
        ))

    enc = get("auth", "htpasswd_encryption", "bcrypt").lower()
    if auth_type == "htpasswd" and enc in {"plain", "md5", "sha1", "ssha", "sha512", "crypt"}:
        findings.append(Finding(
            "RAD-002", "CRITICAL", "auth.htpasswd_encryption",
            f"Weak password hash scheme '{enc}' configured for htpasswd.",
            "Set auth.htpasswd_encryption = bcrypt."
        ))

    try:
        delay = float(get("auth", "delay", "1"))
    except ValueError:
        delay = 0.0
    if delay <= 0:
        findings.append(Finding(
            "RAD-003", "HIGH", "auth.delay",
            f"auth.delay = {delay} disables failed-login throttling.",
            "Set auth.delay = 1 (or higher) to slow credential brute-force attempts."
        ))

    hosts = get("server", "hosts", "127.0.0.1:5232")
    ssl = _parse_bool(get("server", "ssl", "False"))
    exposed = False
    for entry in [x.strip() for x in hosts.split(",") if x.strip()]:
        if entry.startswith("["):
            end = entry.find("]")
            host_part = entry[1:end] if end != -1 else entry
        elif entry.count(":") == 1:
            host_part = entry.split(":", 1)[0]
        elif entry.startswith(":::"):
            host_part = "::"
        else:
            host_part = entry
        if host_part in {"", "*"}:
            exposed = True
            break
        try:
            if ipaddress.ip_address(host_part).is_unspecified:
                exposed = True
                break
        except ValueError:
            pass
    if exposed and not ssl:
        findings.append(Finding(
            "RAD-004", "HIGH", "server.hosts / server.ssl",
            f"Radicale binds to wildcard address ({hosts}) with server.ssl = False.",
            "Bind to 127.0.0.1:5232 behind a TLS reverse proxy or enable server.ssl = True."
        ))

    rights_type = get("rights", "type", "owner_only").lower()
    if rights_type in {"authenticated", "owner_write"}:
        findings.append(Finding(
            "RAD-005", "HIGH", "rights.type",
            f"rights.type = {rights_type} permits cross-user read/write access across calendars.",
            "Use rights.type = owner_only or a least-privilege from_file ACL."
        ))

    try:
        max_conn = int(get("server", "max_connections", "0"))
    except ValueError:
        max_conn = 0
    if max_conn <= 0 or max_conn > 1000:
        findings.append(Finding(
            "RAD-006", "MEDIUM", "server.max_connections",
            f"server.max_connections={max_conn} lacks a sensible upper bound (DoS risk).",
            "Set server.max_connections = 20..200 matching expected client concurrency."
        ))

    try:
        max_len = int(get("server", "max_content_length", "100000000"))
    except ValueError:
        max_len = 0
    if max_len <= 0 or max_len > 200_000_000:
        findings.append(Finding(
            "RAD-007", "MEDIUM", "server.max_content_length",
            f"server.max_content_length={max_len} allows huge request bodies.",
            "Cap server.max_content_length (e.g., 10000000 = 10 MB)."
        ))

    if not _parse_bool(get("logging", "mask_passwords", "True"), True):
        findings.append(Finding(
            "RAD-008", "HIGH", "logging.mask_passwords",
            "logging.mask_passwords = False can write plaintext credentials into server logs.",
            "Set logging.mask_passwords = True."
        ))

    if get("logging", "level", "warning").lower() == "debug":
        findings.append(Finding(
            "RAD-009", "LOW", "logging.level",
            "logging.level = debug emits verbose request/header traces.",
            "Use logging.level = info or warning in production."
        ))

    has_hsts = cfg.has_section("headers") and any(k.lower() == "strict-transport-security" for k in cfg.options("headers"))
    if not has_hsts:
        findings.append(Finding(
            "RAD-010", "LOW", "headers.Strict-Transport-Security",
            "No Strict-Transport-Security header configured under [headers].",
            "Add Strict-Transport-Security = max-age=31536000; includeSubDomains under [headers]."
        ))

    return findings


def score_findings(findings: List[Finding]) -> int:
    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    return max(0, 100 - sum(weights.get(f.severity, 5) for f in findings))


def run_self_test() -> None:
    insecure = """
[server]
hosts = 0.0.0.0:5232
ssl = False
max_connections = 0
max_content_length = 999999999

[auth]
type = htpasswd
htpasswd_encryption = plain
delay = 0

[rights]
type = authenticated

[logging]
level = debug
mask_passwords = False
"""
    insecure_noauth = """
[server]
hosts = 127.0.0.1:5232
max_connections = 50
max_content_length = 10000000
[auth]
type = none
delay = 1
[rights]
type = owner_only
[headers]
Strict-Transport-Security = max-age=31536000
"""
    hardened = """
[server]
hosts = 127.0.0.1:5232
ssl = False
max_connections = 50
max_content_length = 10000000

[auth]
type = htpasswd
htpasswd_filename = /etc/radicale/users
htpasswd_encryption = bcrypt
delay = 2

[rights]
type = owner_only

[logging]
level = warning
mask_passwords = True

[headers]
Strict-Transport-Security = max-age=31536000; includeSubDomains
"""
    c1 = configparser.ConfigParser(interpolation=None); c1.read_string(insecure)
    c2 = configparser.ConfigParser(interpolation=None); c2.read_string(insecure_noauth)
    c3 = configparser.ConfigParser(interpolation=None); c3.read_string(hardened)
    f1, f2, f3 = audit_radicale(c1), audit_radicale(c2), audit_radicale(c3)
    assert len(f1) == 9, f"Expected 9 findings on insecure htpasswd fixture, got {len(f1)}"
    assert any(f.rule_id == "RAD-001" for f in f2), "Expected RAD-001 on auth.type=none fixture"
    assert len(f3) == 0, f"Expected 0 findings on hardened fixture, got {f3}"
    print(f"SELF-TEST PASS: insecure={len(f1)} findings (score={score_findings(f1)}), noauth=RAD-001 triggered, hardened={len(f3)} findings (score={score_findings(f3)})")


def main() -> int:
    ap = argparse.ArgumentParser(description="Radicale INI config security auditor")
    ap.add_argument("config", nargs="?", help="Path to Radicale config file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.config:
        ap.error("Provide a Radicale config path or --self-test")
    cfg_path = Path(args.config)
    if not cfg_path.is_file():
        print(f"Error: config file not found: {cfg_path}", file=sys.stderr)
        return 2
    cfg = configparser.ConfigParser(interpolation=None)
    try:
        cfg.read_string(cfg_path.read_text(encoding="utf-8"))
    except (OSError, configparser.Error) as exc:
        print(f"Error parsing {cfg_path}: {exc}", file=sys.stderr)
        return 2
    findings = audit_radicale(cfg)
    score = score_findings(findings)
    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=False))
    else:
        print(f"Radicale Security Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.section_key}): {f.message} -> {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
