#!/usr/bin/env python3
"""Focalboard (mattermost/focalboard) config.json Offline Security Auditor."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}
WEAK_SECRETS = {"", "password", "focalboard", "postgres", "secret", "changeme", "123456", "admin"}


def is_loopback_url(url: str) -> bool:
    if not isinstance(url, str) or not url.strip():
        return False
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return host in LOOPBACK_HOSTS


def is_non_loopback_http(url: str) -> bool:
    if not isinstance(url, str) or not url.lower().startswith("http://"):
        return False
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return True
    return bool(host) and host not in LOOPBACK_HOSTS


def extract_db_password(dbconfig: str) -> str | None:
    """Extract DB password cleanly from URL DSN or key=value DSN without flagging port numbers."""
    if "://" in dbconfig:
        try:
            parsed = urlparse(dbconfig)
            if parsed.password is not None:
                return parsed.password
        except ValueError:
            pass
    kv_match = re.search(r"(?:^|\s)password=([^\s&]+)", dbconfig, flags=re.IGNORECASE)
    if kv_match:
        return kv_match.group(1).strip("'\"")
    return None


def audit_focalboard(config_text: str) -> dict[str, Any]:
    try:
        cfg = json.loads(config_text)
    except json.JSONDecodeError as exc:
        return {
            "score": 0,
            "findings_count": 1,
            "findings": [{"rule_id": "FB-000", "severity": "CRITICAL", "message": f"Invalid JSON in config.json: {exc}"}],
        }
    if not isinstance(cfg, dict):
        return {
            "score": 0,
            "findings_count": 1,
            "findings": [{"rule_id": "FB-000", "severity": "CRITICAL", "message": "Focalboard config.json root must be a JSON object."}],
        }
    findings: list[dict[str, Any]] = []

    # FB-001: Plaintext HTTP serverRoot on non-loopback host
    server_root = str(cfg.get("serverRoot", ""))
    if is_non_loopback_http(server_root):
        findings.append({
            "rule_id": "FB-001", "severity": "HIGH",
            "message": f"serverRoot '{server_root}' uses unencrypted HTTP on a non-loopback host.",
        })

    # FB-002: Public shared boards enabled
    if cfg.get("enablePublicSharedBoards") is True:
        findings.append({
            "rule_id": "FB-002", "severity": "HIGH",
            "message": "enablePublicSharedBoards=true allows unauthenticated public board links; disable unless strictly required.",
        })

    # FB-003: TLS disabled when exposing non-loopback serverRoot (strict hostname check)
    if cfg.get("useSSL") is False and server_root and not is_loopback_url(server_root):
        findings.append({
            "rule_id": "FB-003", "severity": "MEDIUM",
            "message": "useSSL=false with external serverRoot; ensure TLS termination is enforced at a trusted reverse proxy.",
        })

    # FB-004: Telemetry enabled
    if cfg.get("telemetry") is True:
        findings.append({
            "rule_id": "FB-004", "severity": "LOW",
            "message": "telemetry=true sends usage analytics externally; disable for private deployments.",
        })

    # FB-005 & FB-006: Database DSN TLS mode and embedded weak password
    dbtype = str(cfg.get("dbtype", "")).lower()
    dbconfig = str(cfg.get("dbconfig", ""))
    if dbtype in {"postgres", "mysql"}:
        low_db = dbconfig.lower()
        parsed_db = urlparse(dbconfig) if "://" in dbconfig else None
        db_host = (parsed_db.hostname or "").lower() if parsed_db else ""
        qs = parse_qs(parsed_db.query.lower()) if parsed_db else {}
        ssl_modes = qs.get("sslmode", [])
        tls_vals = qs.get("tls", [])
        weak_tls = (
            any(m in {"disable", "allow", "prefer"} for m in ssl_modes)
            or any(t in {"false", "skip-verify"} for t in tls_vals)
            or "sslmode=disable" in low_db
            or "sslmode=allow" in low_db
            or "sslmode=prefer" in low_db
            or "tls=false" in low_db
            or (db_host and db_host not in LOOPBACK_HOSTS and not ssl_modes and not tls_vals and "sslmode=" not in low_db and "tls=" not in low_db)
        )
        if weak_tls:
            findings.append({
                "rule_id": "FB-005", "severity": "HIGH",
                "message": f"dbconfig for {dbtype} lacks strict transport TLS (require sslmode=require|verify-ca|verify-full or tls=true).",
            })
        pw = extract_db_password(dbconfig)
        if pw is not None and (pw.lower() in WEAK_SECRETS or len(pw) < 12):
            findings.append({
                "rule_id": "FB-006", "severity": "CRITICAL",
                "message": "Weak or short database password embedded in dbconfig.",
            })

    # FB-007: Prometheus metrics bound to 0.0.0.0, [::], or empty host (:9092)
    prom_addr = str(cfg.get("prometheus_address", "")).strip()
    if prom_addr.startswith(":") or prom_addr.startswith("0.0.0.0:") or prom_addr.startswith("[::]:"):
        findings.append({
            "rule_id": "FB-007", "severity": "HIGH",
            "message": f"prometheus_address='{prom_addr}' exposes metrics on all interfaces; bind 127.0.0.1:<port>.",
        })

    # FB-008: Excessive session_expire_time (> 30 days = 2592000s)
    sess_exp = cfg.get("session_expire_time")
    if isinstance(sess_exp, (int, float)) and sess_exp > 2592000:
        findings.append({
            "rule_id": "FB-008", "severity": "MEDIUM",
            "message": f"session_expire_time={sess_exp}s exceeds 30 days (2592000s); tighten session lifetime.",
        })

    # FB-009: Debug logging enabled (parse logging_cfg_json when valid JSON)
    debug_enabled = str(cfg.get("logLevel", "")).lower() == "debug"
    log_cfg_raw = cfg.get("logging_cfg_json")
    if not debug_enabled and log_cfg_raw:
        if isinstance(log_cfg_raw, str):
            try:
                log_cfg_obj = json.loads(log_cfg_raw)
                if isinstance(log_cfg_obj, dict):
                    debug_enabled = any(
                        str(log_cfg_obj.get(k, "")).lower() == "debug"
                        for k in ("level", "consoleLevel", "fileLevel", "ConsoleLevel", "FileLevel")
                    )
            except json.JSONDecodeError:
                debug_enabled = "debug" in log_cfg_raw.lower()
        elif isinstance(log_cfg_raw, dict):
            debug_enabled = any(
                str(log_cfg_raw.get(k, "")).lower() == "debug"
                for k in ("level", "consoleLevel", "fileLevel", "ConsoleLevel", "FileLevel")
            )
    if debug_enabled:
        findings.append({
            "rule_id": "FB-009", "severity": "MEDIUM",
            "message": "Debug logging enabled; may record session cookies or board contents in logs.",
        })

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}


def _self_test() -> None:
    vuln_cfg = json.dumps({
        "serverRoot": "http://boards.corp.example.com/localhost",
        "port": 8000,
        "dbtype": "postgres",
        "dbconfig": "postgres://focalboard:changeme@db.internal:5432/focalboard?sslmode=prefer",
        "useSSL": False,
        "enablePublicSharedBoards": True,
        "telemetry": True,
        "prometheus_address": "[::]:9092",
        "session_expire_time": 7776000,
        "logging_cfg_json": json.dumps({"consoleLevel": "DEBUG"}),
    })
    res_v = audit_focalboard(vuln_cfg)
    rule_ids = {f["rule_id"] for f in res_v["findings"]}
    expected = {"FB-001", "FB-002", "FB-003", "FB-004", "FB-005", "FB-006", "FB-007", "FB-008", "FB-009"}
    assert expected.issubset(rule_ids), f"Missing rules: {expected - rule_ids}"
    assert res_v["score"] == 0

    # Regression test: passwordless DSN with :5432 port must NOT trigger FB-006!
    hardened_cfg = json.dumps({
        "serverRoot": "https://boards.corp.example.com",
        "port": 8000,
        "dbtype": "postgres",
        "dbconfig": "postgres://focalboard@db.internal:5432/focalboard?sslmode=verify-full",
        "useSSL": True,
        "enablePublicSharedBoards": False,
        "telemetry": False,
        "prometheus_address": "127.0.0.1:9092",
        "session_expire_time": 86400,
        "logging_cfg_json": json.dumps({"consoleLevel": "INFO", "file": "/var/log/debug_archive.log"}),
    })
    res_h = audit_focalboard(hardened_cfg)
    assert res_h["findings_count"] == 0, f"False positives: {res_h['findings']}"
    assert res_h["score"] == 100
    print(f"FOCALBOARD AUDITOR SELF-TEST PASS: vuln_rules={len(rule_ids)}/9, hardened_fp=0, port_no_fp=True")


if __name__ == "__main__":
    if len(sys.argv) == 1 or sys.argv[1] == "--self-test":
        _self_test()
    else:
        out = audit_focalboard(Path(sys.argv[1]).read_text(encoding="utf-8"))
        print(json.dumps(out, indent=2, ensure_ascii=False))
