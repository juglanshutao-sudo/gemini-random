#!/usr/bin/env python3
"""Donetick (donetick/donetick) selfhosted.yaml Offline Security Auditor."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}
WEAK_SECRETS = {
    "", "changeme", "secret", "donetick", "change_this_to_a_very_long_secret",
    "change-me", "password", "123456", "your-secret-key", "supersecret",
}
ENV_VAR_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")


def strip_comment(val: str) -> str:
    in_s = in_d = escaped = False
    for i, ch in enumerate(val):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_d:
            escaped = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d and (i == 0 or val[i - 1].isspace()):
            return val[:i].strip()
    return val.strip()


def unquote(val: str) -> str:
    val = strip_comment(val)
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


def parse_yaml_kv(text: str) -> dict[str, tuple[str, int]]:
    out: dict[str, tuple[str, int]] = {}
    stack: list[tuple[int, str]] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.lstrip(" ")
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(stripped)
        if stripped.startswith("- "):
            item_val = unquote(stripped[2:].strip())
            if stack:
                parent = ".".join(k for _, k in stack).lower()
                prev = out.get(parent, ("", lineno))[0]
                out[parent] = ((prev + "," + item_val).lstrip(","), lineno)
            continue
        if ":" not in stripped:
            continue
        k, rest = stripped.split(":", 1)
        k = k.strip().strip('"').strip("'")
        v = unquote(rest.strip())
        while stack and stack[-1][0] >= indent:
            stack.pop()
        path = ".".join([name for _, name in stack] + [k]) if stack else k
        if v == "":
            stack.append((indent, k))
        else:
            out[path.lower()] = (v, lineno)
    return out


def is_non_loopback_http(url: str) -> bool:
    if not url.lower().startswith("http://"):
        return False
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return True
    return bool(host) and host not in LOOPBACK_HOSTS


def audit_donetick(yaml_text: str) -> dict[str, Any]:
    kv = parse_yaml_kv(yaml_text)
    findings: list[dict[str, Any]] = []

    # DT-001: Weak or short jwt.secret (< 32 chars or default placeholder)
    jwt_sec, line = kv.get("jwt.secret", ("", 0))
    if not jwt_sec or jwt_sec.lower() in WEAK_SECRETS or (not ENV_VAR_RE.match(jwt_sec) and len(jwt_sec) < 32):
        findings.append({
            "rule_id": "DT-001", "severity": "CRITICAL", "line": line,
            "message": "jwt.secret is missing, default, or < 32 chars; use a >= 32-byte random secret or ${ENV_VAR}.",
        })

    # DT-002: Public signup left open (is_user_creation_disabled: false)
    signup_dis, line = kv.get("is_user_creation_disabled", ("", 0))
    if signup_dis.lower() == "false":
        findings.append({
            "rule_id": "DT-002", "severity": "HIGH", "line": line,
            "message": "is_user_creation_disabled=false allows arbitrary public account registration.",
        })

    # DT-003: Wildcard CORS allow_origins
    cors_val, line = kv.get("server.cors_allow_origins", ("", 0))
    if "*" in [c.strip() for c in cors_val.split(",") if c.strip()]:
        findings.append({
            "rule_id": "DT-003", "severity": "HIGH", "line": line,
            "message": "server.cors_allow_origins contains wildcard '*'; restrict to exact frontend origin(s).",
        })

    # DT-004: Rate limiting disabled (rate_limit <= 0)
    rl_val, line = kv.get("server.rate_limit", ("", 0))
    if rl_val:
        try:
            if float(rl_val) <= 0:
                findings.append({
                    "rule_id": "DT-004", "severity": "MEDIUM", "line": line,
                    "message": f"server.rate_limit={rl_val} disables API rate limiting.",
                })
        except ValueError:
            pass

    # DT-005: Plaintext weak DB password (field or embedded in DSN)
    db_pw, line = kv.get("database.password", ("", 0))
    if db_pw and not ENV_VAR_RE.match(db_pw) and (db_pw.lower() in WEAK_SECRETS or len(db_pw) < 12):
        findings.append({
            "rule_id": "DT-005", "severity": "CRITICAL", "line": line,
            "message": "database.password is weak or short; use a strong secret injected via ${ENV_VAR}.",
        })
    db_dsn, dsn_line = kv.get("database.dsn", ("", 0))
    if db_dsn and "://" in db_dsn:
        try:
            dsn_pw = urlparse(db_dsn).password
            if dsn_pw and not ENV_VAR_RE.match(dsn_pw) and (dsn_pw.lower() in WEAK_SECRETS or len(dsn_pw) < 12):
                findings.append({
                    "rule_id": "DT-005", "severity": "CRITICAL", "line": dsn_line,
                    "message": "Weak or short database password embedded in database.dsn.",
                })
        except ValueError:
            pass

    # DT-006: Database TLS disabled or downgradeable
    if any(
        any(bad in v.lower() for bad in ("sslmode=disable", "sslmode=allow", "sslmode=prefer", "tls=false"))
        for v, _ in kv.values()
    ):
        findings.append({
            "rule_id": "DT-006", "severity": "HIGH",
            "message": "Database connection disables or weakens TLS (sslmode=disable|allow|prefer or tls=false).",
        })

    # DT-007: Non-loopback plaintext HTTP in public_url / oauth2 URLs
    for key in ("server.public_url", "oauth2.redirect_url", "oauth2.auth_url", "oauth2.token_url"):
        val, line = kv.get(key, ("", 0))
        if val and is_non_loopback_http(val):
            findings.append({
                "rule_id": "DT-007", "severity": "HIGH", "line": line,
                "message": f"{key} uses unencrypted HTTP on non-loopback host: {val}",
            })

    # DT-008: Hardcoded Telegram/Pushover/OAuth2 secrets
    for key in ("telegram.token", "pushover.token", "oauth2.client_secret"):
        val, line = kv.get(key, ("", 0))
        if val and not ENV_VAR_RE.match(val):
            findings.append({
                "rule_id": "DT-008", "severity": "HIGH", "line": line,
                "message": f"Hardcoded secret in {key} (line {line}); inject via ${{ENV_VAR}}.",
            })

    # DT-009: Debug logging enabled
    log_lvl, line = kv.get("logging.level", ("", 0))
    if log_lvl.lower() == "debug":
        findings.append({
            "rule_id": "DT-009", "severity": "MEDIUM", "line": line,
            "message": "logging.level=debug may leak JWTs or user payloads in server logs.",
        })

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}


def _self_test() -> None:
    vuln_yaml = """
is_user_creation_disabled: false
jwt:
  secret: change_this_to_a_very_long_secret
server:
  public_url: http://chores.corp.example.com
  cors_allow_origins:
    - "*"
  rate_limit: 0
database:
  type: postgres
  password: changeme
  dsn: postgres://donetick:weak@db.internal:5432/donetick?sslmode=prefer
oauth2:
  redirect_url: http://chores.corp.example.com/auth/callback
  client_secret: hardcoded_oauth_secret
logging:
  level: debug
"""
    res_v = audit_donetick(vuln_yaml)
    rule_ids = {f["rule_id"] for f in res_v["findings"]}
    expected = {"DT-001", "DT-002", "DT-003", "DT-004", "DT-005", "DT-006", "DT-007", "DT-008", "DT-009"}
    assert expected.issubset(rule_ids), f"Missing rules: {expected - rule_ids}"
    assert res_v["score"] == 0

    hardened_yaml = """
is_user_creation_disabled: true
jwt:
  secret: ${DONETICK_JWT_SECRET}
server:
  public_url: https://chores.corp.example.com
  cors_allow_origins:
    - https://chores.corp.example.com
  rate_limit: 300
database:
  type: postgres
  password: ${DONETICK_DB_PASSWORD}
  dsn: postgres://donetick@db.internal:5432/donetick?sslmode=verify-full
oauth2:
  redirect_url: https://chores.corp.example.com/auth/callback
  client_secret: ${DONETICK_OAUTH_SECRET}
logging:
  level: info
"""
    res_h = audit_donetick(hardened_yaml)
    assert res_h["findings_count"] == 0, f"False positives: {res_h['findings']}"
    assert res_h["score"] == 100
    print(f"DONETICK AUDITOR SELF-TEST PASS: vuln_rules={len(rule_ids)}/9, hardened_fp=0")


if __name__ == "__main__":
    if len(sys.argv) == 1 or sys.argv[1] == "--self-test":
        _self_test()
    else:
        out = audit_donetick(Path(sys.argv[1]).read_text(encoding="utf-8"))
        print(json.dumps(out, indent=2, ensure_ascii=False))
