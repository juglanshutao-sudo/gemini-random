#!/usr/bin/env python3
"""Gotify Self-Hosted Notification Server config.yml Security Auditor (v1.0).

Audits Gotify config.yml for default admin credentials, open registration,
low bcrypt passstrength, CORS wildcard origins, missing TLS on non-loopback
bindings, and weak external database credentials.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List

import yaml

WEAK = {"", "admin", "password", "gotify", "changeme", "123456", "default", "secret"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str


def _is_loopback(addr: str) -> bool:
    return (addr or "").strip().lower().strip("[]") in {"127.0.0.1", "localhost", "::1"}


def audit_config(cfg: Dict[str, Any]) -> List[Finding]:
    findings: List[Finding] = []
    if not isinstance(cfg, dict):
        return [Finding("GOT-INVALID", "CRITICAL", "$", "Config must be a YAML mapping.", "Provide valid config.yml.")]

    # 1. Default user password
    du = cfg.get("defaultuser") or {}
    if isinstance(du, dict):
        pw = str(du.get("pass", "")).strip()
        if pw.lower() in WEAK or len(pw) < 14 or len(set(pw)) < 6:
            findings.append(Finding(
                "GOT-DEFAULT-PASS", "CRITICAL", "defaultuser.pass",
                "defaultuser.pass is default ('admin'), weak, or shorter than 14 characters.",
                "Set a strong random 16+ char defaultuser.pass and rotate after bootstrap.",
            ))

    # 2. Public registration
    if cfg.get("registration") is True:
        findings.append(Finding(
            "GOT-OPEN-REG", "HIGH", "registration",
            "Public user registration is enabled (registration: true).",
            "Set registration: false for private notification servers.",
        ))

    # 3. Password hashing cost (bcrypt)
    ps = cfg.get("passstrength", 10)
    try:
        if int(ps) < 10:
            findings.append(Finding(
                "GOT-WEAK-BCRYPT", "MEDIUM", "passstrength",
                f"passstrength={ps} is below recommended bcrypt cost >= 10.",
                "Set passstrength to 10–12.",
            ))
    except (TypeError, ValueError):
        findings.append(Finding("GOT-BAD-BCRYPT", "MEDIUM", "passstrength", "Invalid passstrength value.", "Use integer >= 10."))

    # 4. Server TLS & CORS
    srv = cfg.get("server") or {}
    if isinstance(srv, dict):
        listen = str(srv.get("listenaddr", "")).strip()
        ssl = srv.get("ssl") or {}
        ssl_on = isinstance(ssl, dict) and ssl.get("enabled") is True
        if not ssl_on and not _is_loopback(listen):
            findings.append(Finding(
                "GOT-NO-TLS", "HIGH", "server.ssl.enabled",
                f"TLS is disabled on non-loopback listenaddr='{listen or '0.0.0.0'}'.",
                "Bind server.listenaddr to 127.0.0.1 behind a TLS reverse proxy or enable server.ssl.enabled: true.",
            ))
        cors = srv.get("cors") or {}
        if isinstance(cors, dict):
            raw_origins = cors.get("alloworigins") or []
            origins = [raw_origins] if isinstance(raw_origins, str) else list(raw_origins)
            if any(str(o).strip() in {"*", ".*", ".+", "^.*$", "https?://.*"} for o in origins):
                findings.append(Finding(
                    "GOT-CORS-WILDCARD", "HIGH", "server.cors.alloworigins",
                    "CORS alloworigins permits wildcard origin ('*').",
                    "Restrict server.cors.alloworigins to explicit trusted HTTPS origins.",
                ))

    # 5. Database dialect & password
    db = cfg.get("database") or {}
    if isinstance(db, dict):
        dialect = str(db.get("dialect", "sqlite3")).lower()
        conn = str(db.get("connection", ""))
        if dialect in {"postgres", "mysql"}:
            if "sslmode=disable" in conn.lower() or "tls=false" in conn.lower():
                findings.append(Finding(
                    "GOT-DB-SSL-OFF", "HIGH", "database.connection",
                    "External SQL database disables SSL (sslmode=disable).",
                    "Use sslmode=require or verify-full.",
                ))
            if "password=" in conn.lower():
                part = conn.lower().split("password=", 1)[1].split()[0]
                if part in WEAK or len(part) < 14:
                    findings.append(Finding(
                        "GOT-DB-PASS", "CRITICAL", "database.connection",
                        "Database password in database.connection is weak or <14 chars.",
                        "Use a strong 16+ char database password.",
                    ))

    return findings


def run_self_test() -> None:
    bad = """
server:
  listenaddr: ""
  ssl:
    enabled: false
  cors:
    alloworigins:
      - "*"
database:
  dialect: postgres
  connection: "host=pg.corp.example user=gotify password=admin sslmode=disable"
defaultuser:
  name: admin
  pass: admin
passstrength: 6
registration: true
"""
    f_bad = audit_config(yaml.safe_load(bad))
    ids = {f.rule_id for f in f_bad}
    for req in ("GOT-DEFAULT-PASS", "GOT-OPEN-REG", "GOT-WEAK-BCRYPT", "GOT-NO-TLS",
                "GOT-CORS-WILDCARD", "GOT-DB-SSL-OFF", "GOT-DB-PASS"):
        assert req in ids, f"Missing {req}; got {ids}"

    good = """
server:
  listenaddr: 127.0.0.1
  ssl:
    enabled: false
  cors:
    alloworigins:
      - "https://notify.corp.example"
database:
  dialect: sqlite3
  connection: data/gotify.db
defaultuser:
  name: ops_root
  pass: "K9#mP2vQ8xL4nR7tW1z"
passstrength: 12
registration: false
"""
    f_ok = audit_config(yaml.safe_load(good))
    assert len(f_ok) == 0, f"Expected 0 findings on hardened config, got {f_ok}"
    print(f"GOTIFY SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_ok)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Gotify config.yml security auditor")
    ap.add_argument("config_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        ap.error("Provide config_file or --self-test")
    findings = audit_config(yaml.safe_load(Path(args.config_file).read_text(encoding="utf-8")))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.path}): {f.message} -> {f.remediation}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
