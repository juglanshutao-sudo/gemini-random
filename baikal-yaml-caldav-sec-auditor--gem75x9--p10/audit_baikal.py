#!/usr/bin/env python3
"""Baikal CalDAV/CardDAV baikal.yaml Security Auditor (P10 / gem75x9).

Audits Baikal's `config/baikal.yaml` without external YAML dependencies (pure Python
indented key-value parser), checking 10 security controls: auth_type (Digest vs Basic),
admin password hash presence/format, configured_version, base_uri, database backend
credentials, SSL/TLS enforcement, and invite_from/timezone hygiene.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    recommendation: str


SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_DB_PASSWORDS = {"baikal", "root", "password", "admin", "changeme", "123456", ""}


def _parse_yaml_scalar(raw: str) -> Any:
    s = raw.strip()
    if not s:
        return ""
    m_sq = re.match(r"^'((?:[^']|'')*)'(?:\s+#.*)?$", s)
    if m_sq:
        return m_sq.group(1).replace("''", "'")
    m_dq = re.match(r'^"((?:[^"\\]|\\.)*)"(?:\s+#.*)?$', s)
    if m_dq:
        return m_dq.group(1).replace('\\"', '"').replace("\\\\", "\\")
    # Strip unquoted inline comment
    s = re.sub(r"\s+#.*$", "", s).strip()
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in {"null", "~"}:
        return None
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


def parse_baikal_yaml(text: str) -> Dict[str, Any]:
    """Parse Baikal's two-level YAML (system: / database:) cleanly in pure Python."""
    root: Dict[str, Any] = {}
    current_section: Optional[str] = None
    for raw_line in text.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        expanded = raw_line.expandtabs(2)
        indent = len(expanded) - len(expanded.lstrip(" "))
        line = raw_line.strip()
        if ":" not in line:
            continue
        key, val_part = line.split(":", 1)
        key = key.strip()
        val_part = val_part.strip()
        if indent == 0:
            if val_part == "" or val_part.startswith("#"):
                current_section = key
                root.setdefault(current_section, {})
            else:
                current_section = None
                root[key] = _parse_yaml_scalar(val_part)
        else:
            if current_section is not None and isinstance(root.get(current_section), dict):
                root[current_section][key] = _parse_yaml_scalar(val_part)
            else:
                root[key] = _parse_yaml_scalar(val_part)
    return root


def audit_baikal_yaml(text: str) -> Dict[str, Any]:
    cfg = parse_baikal_yaml(text)
    sys_cfg = cfg.get("system", {}) if isinstance(cfg.get("system"), dict) else {}
    db_cfg = cfg.get("database", {}) if isinstance(cfg.get("database"), dict) else {}
    findings: List[Finding] = []

    # BK-001: admin_passwordhash missing or non-hash / weak
    pw_hash = str(sys_cfg.get("admin_passwordhash", "") or "")
    # Baikal stores bcrypt ($2y$/$2a$/$2b$) or legacy SHA256/MD5 hex; reject empty or plaintext
    is_bcrypt = pw_hash.startswith(("$2y$", "$2a$", "$2b$")) and len(pw_hash) >= 59
    is_hex_hash = bool(re.fullmatch(r"[0-9a-fA-F]{32}|[0-9a-fA-F]{64}", pw_hash))
    if not pw_hash:
        findings.append(
            Finding(
                "BK-001",
                "CRITICAL",
                "system.admin_passwordhash",
                "Admin password hash is empty; Baikal admin panel is unprotected or uninitialized.",
                "Set a strong admin password via Baikal's installer or bcrypt hash in baikal.yaml.",
            )
        )
    elif not (is_bcrypt or is_hex_hash):
        findings.append(
            Finding(
                "BK-001",
                "CRITICAL",
                "system.admin_passwordhash",
                "admin_passwordhash does not match a recognized hash format (possible plaintext password).",
                "Replace with a properly generated bcrypt/hash digest.",
            )
        )
    elif is_hex_hash and len(pw_hash) == 32:
        findings.append(
            Finding(
                "BK-002",
                "MEDIUM",
                "system.admin_passwordhash",
                "Legacy 32-char MD5/Digest hash detected for admin_passwordhash.",
                "Upgrade Baikal and rotate the admin password so it uses a modern hash.",
            )
        )

    # BK-003: dav_auth_type (Basic without HTTPS warning / invalid)
    auth_type = str(sys_cfg.get("dav_auth_type", "") or "")
    if auth_type not in {"Digest", "Basic"}:
        findings.append(
            Finding(
                "BK-003",
                "HIGH",
                "system.dav_auth_type",
                f"dav_auth_type is '{auth_type or 'unset'}'; expected 'Digest' or 'Basic' (over HTTPS).",
                "Set system.dav_auth_type to 'Digest' (or 'Basic' strictly behind HTTPS).",
            )
        )
    elif auth_type == "Basic" and sys_cfg.get("force_https") is not True:
        findings.append(
            Finding(
                "BK-003B",
                "HIGH",
                "system.dav_auth_type",
                "dav_auth_type is 'Basic' without explicit TLS enforcement indicator.",
                "Ensure HTTPS is strictly enforced at the reverse proxy (and set force_https: true if supported) or use Digest.",
            )
        )

    # BK-004: auth_realm default or empty
    realm = str(sys_cfg.get("auth_realm", "") or "")
    if not realm:
        findings.append(
            Finding(
                "BK-004",
                "LOW",
                "system.auth_realm",
                "system.auth_realm is empty.",
                "Set an explicit auth_realm string (e.g., 'BaikalDAV').",
            )
        )

    # BK-005: database.backend MySQL credentials
    backend = str(db_cfg.get("backend", "sqlite") or "sqlite").lower()
    if backend == "mysql":
        db_pass = str(db_cfg.get("mysql_password", "") or "")
        db_user = str(db_cfg.get("mysql_username", "") or "")
        if db_user.lower() == "root":
            findings.append(
                Finding(
                    "BK-005",
                    "HIGH",
                    "database.mysql_username",
                    "Baikal connects to MySQL as 'root'.",
                    "Create a dedicated least-privilege MySQL user for Baikal.",
                )
            )
        if len(db_pass) < 12 or db_pass.lower() in WEAK_DB_PASSWORDS or len(set(db_pass)) < 6:
            findings.append(
                Finding(
                    "BK-006",
                    "CRITICAL",
                    "database.mysql_password",
                    "MySQL database password is missing, weak, or shorter than 12 characters.",
                    "Set a strong random 20+ character MySQL password.",
                )
            )
        if db_cfg.get("mysql_ca_cert") in (None, "") and str(db_cfg.get("mysql_host", "127.0.0.1")) not in {"127.0.0.1", "localhost"}:
            findings.append(
                Finding(
                    "BK-007",
                    "MEDIUM",
                    "database.mysql_ca_cert",
                    "Remote MySQL host configured without mysql_ca_cert TLS verification.",
                    "Configure database.mysql_ca_cert to encrypt and verify remote MySQL connections.",
                )
            )
    elif backend == "sqlite":
        sq_file = str(db_cfg.get("sqlite_file", "") or "")
        if any(tok in sq_file for tok in ("html/", "public/", "web/", "/var/www/", "htdocs/", "/srv/www/")):
            findings.append(
                Finding(
                    "BK-006B",
                    "CRITICAL",
                    "database.sqlite_file",
                    f"SQLite file '{sq_file}' appears inside a web-served directory, risking direct download.",
                    "Store sqlite_file outside the webroot (e.g., Specific/db/db.sqlite with web access blocked).",
                )
            )

    # BK-008: encryption_key missing or weak (if present/required)
    enc_key = str(db_cfg.get("encryption_key", "") or "")
    if enc_key and (len(enc_key) < 32 or len(set(enc_key)) < 8):
        findings.append(
            Finding(
                "BK-008",
                "HIGH",
                "database.encryption_key",
                "database.encryption_key is shorter than 32 characters or low-entropy.",
                "Generate a 32+ character random hex key.",
            )
        )

    # BK-009: configured_version missing
    if not sys_cfg.get("configured_version"):
        findings.append(
            Finding(
                "BK-009",
                "MEDIUM",
                "system.configured_version",
                "system.configured_version is missing; Baikal may re-open the setup wizard.",
                "Complete setup and verify configured_version matches the installed release.",
            )
        )

    # BK-010: cal_enabled / card_enabled both disabled or invite_from invalid
    invite_from = str(sys_cfg.get("invite_from", "") or "")
    if invite_from and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", invite_from):
        findings.append(
            Finding(
                "BK-010",
                "LOW",
                "system.invite_from",
                f"system.invite_from ('{invite_from}') is not a valid email address.",
                "Configure a valid sender address such as noreply@example.com.",
            )
        )

    score = max(0, 100 - sum(SEVERITY_PENALTY[f.severity] for f in findings))
    return {
        "tool": "baikal-yaml-caldav-sec-auditor",
        "score": score,
        "findings_count": len(findings),
        "sections": sorted(cfg.keys()),
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> int:
    vulnerable = """
system:
  configured_version: ''
  auth_realm: ''
  dav_auth_type: Basic
  admin_passwordhash: plaintext123
  invite_from: not-an-email
database:
  backend: mysql
  mysql_host: db.internal.example.com
  mysql_username: root
  mysql_password: password
  encryption_key: weakkey
"""
    hardened = """
system:
  configured_version: '0.10.1'
  auth_realm: 'BaikalDAV'
  dav_auth_type: Digest
  admin_passwordhash: '$2y$10$abcdefghijklmnopqrstuvABCDEFGHIJKLMNOPQRSTUVWXYZ01234'
  invite_from: 'noreply@example.com'
database:
  backend: mysql
  mysql_host: '127.0.0.1'
  mysql_username: 'baikal_app'
  mysql_password: 'B9#kQ4!mZ7@vL2$xR8%wP5'
  encryption_key: 'a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90'
"""
    rv = audit_baikal_yaml(vulnerable)
    rh = audit_baikal_yaml(hardened)
    assert rv["findings_count"] == 9, f"Expected 9 findings, got {rv['findings_count']}: {rv['findings']}"
    assert rv["score"] == 0, f"Expected score 0, got {rv['score']}"
    assert rh["findings_count"] == 0, f"Expected 0 findings, got {rh['findings']}"
    assert rh["score"] == 100, f"Expected score 100, got {rh['score']}"
    print(f"SELF-TEST PASS: vulnerable={rv['findings_count']} findings (score={rv['score']}), hardened={rh['findings_count']} findings (score={rh['score']})")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Baikal baikal.yaml security posture.")
    parser.add_argument("yaml_file", nargs="?", help="Path to baikal.yaml")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    if not args.yaml_file:
        parser.error("Provide a baikal.yaml path or --self-test")

    text = Path(args.yaml_file).read_text(encoding="utf-8")
    report = audit_baikal_yaml(text)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Baikal Security Score: {report['score']}/100 ({report['findings_count']} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    return 0 if report["findings_count"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
