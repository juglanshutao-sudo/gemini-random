#!/usr/bin/env python3
"""Glances (nicolargo/glances) glances.conf Offline Security Auditor."""
from __future__ import annotations
import configparser
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}
WEAK_PASSWORDS = {"", "password", "admin", "glances", "secret", "changeme", "123456", "default", "root"}
HASH_PREFIXES = ("$pbkdf2-", "$argon2", "$2a$", "$2b$", "$2y$", "$5$", "$6$", "$scrypt$")
ENV_VAR_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")


def is_non_loopback_http(url: str) -> bool:
    if not url.lower().startswith("http://"):
        return False
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return True
    return bool(host) and host not in LOOPBACK_HOSTS


def audit_glances(conf_text: str) -> dict[str, Any]:
    cp = configparser.ConfigParser(interpolation=None)
    try:
        cp.read_string(conf_text)
    except configparser.Error as exc:
        return {
            "score": 0,
            "findings_count": 1,
            "findings": [{"rule_id": "GL-000", "severity": "CRITICAL", "section": "parser", "message": f"Invalid INI syntax: {exc}"}],
        }
    findings: list[dict[str, Any]] = []

    # GL-001: Plaintext or weak password in [passwords]
    if cp.has_section("passwords"):
        for k, v in cp.items("passwords"):
            val = v.strip().strip('"').strip("'")
            is_hashed = any(val.startswith(p) for p in HASH_PREFIXES)
            if val.lower() in WEAK_PASSWORDS or (not is_hashed and len(val) < 12):
                findings.append({
                    "rule_id": "GL-001", "severity": "CRITICAL",
                    "section": "passwords",
                    "message": f"Weak or plaintext short password for '{k}' in [passwords]; use strong PBKDF2/Argon2/bcrypt hash.",
                })
            elif not is_hashed:
                findings.append({
                    "rule_id": "GL-001", "severity": "HIGH",
                    "section": "passwords",
                    "message": f"Un-hashed plaintext password stored for '{k}' in [passwords].",
                })

    # GL-002: Web/API/XML-RPC bound to 0.0.0.0 or wildcard
    for sec in ("outputs", "web", "restful", "xmlrpc", "prometheus"):
        if cp.has_section(sec):
            for key in ("bind_address", "host", "address"):
                if cp.has_option(sec, key):
                    host = cp.get(sec, key).strip().strip('"').strip("'").lower()
                    if host in {"0.0.0.0", "::", "[::]", "*"}:
                        findings.append({
                            "rule_id": "GL-002", "severity": "HIGH",
                            "section": sec,
                            "message": f"[{sec}] {key}={host} exposes telemetry on all interfaces; bind 127.0.0.1.",
                        })

    # GL-003: Wildcard CORS origins in [outputs] or [web]
    for sec in cp.sections():
        if cp.has_option(sec, "cors_origins"):
            origins = [o.strip().strip('"').strip("'") for o in cp.get(sec, "cors_origins").split(",")]
            if "*" in origins:
                findings.append({
                    "rule_id": "GL-003", "severity": "HIGH",
                    "section": sec,
                    "message": f"[{sec}] cors_origins includes '*'; restrict to trusted dashboard origins.",
                })

    # GL-004: Outbound version check telemetry enabled in [global]
    if cp.has_option("global", "check_update") and cp.get("global", "check_update").strip().lower() in {"true", "1", "yes", "on"}:
        findings.append({
            "rule_id": "GL-004", "severity": "LOW",
            "section": "global",
            "message": "[global] check_update=true leaks version telemetry externally; disable in restricted environments.",
        })

    # GL-005 / GL-006: Plaintext export credentials or unencrypted non-loopback HTTP exporters
    export_sections = ("influxdb", "influxdb2", "elasticsearch", "mqtt", "rabbitmq", "couchdb", "restful", "webhook")
    for sec in export_sections:
        if not cp.has_section(sec):
            continue
        for key in ("password", "token", "api_key"):
            if cp.has_option(sec, key):
                val = cp.get(sec, key).strip().strip('"').strip("'")
                if val.lower() in WEAK_PASSWORDS or (val and not ENV_VAR_RE.match(val) and len(val) < 12):
                    findings.append({
                        "rule_id": "GL-005", "severity": "CRITICAL",
                        "section": sec,
                        "message": f"[{sec}] {key} uses weak/short plaintext credential.",
                    })
        for key in ("protocol", "url", "host"):
            if cp.has_option(sec, key):
                val = cp.get(sec, key).strip().strip('"').strip("'")
                if is_non_loopback_http(val):
                    findings.append({
                        "rule_id": "GL-006", "severity": "HIGH",
                        "section": sec,
                        "message": f"[{sec}] {key}={val} sends telemetry over unencrypted HTTP to a non-loopback host.",
                    })
        if cp.has_option(sec, "protocol") and cp.get(sec, "protocol").strip().lower() == "http":
            host = cp.get(sec, "host", fallback="").strip().strip('"').strip("'").lower()
            if host and host not in LOOPBACK_HOSTS:
                findings.append({
                    "rule_id": "GL-006", "severity": "HIGH",
                    "section": sec,
                    "message": f"[{sec}] protocol=http with remote host '{host}'; switch to https.",
                })

    # GL-007: Shell command execution in [amp_*] sections
    for sec in cp.sections():
        if sec.startswith("amp_") and cp.has_option(sec, "command"):
            cmd = cp.get(sec, "command").strip()
            if any(tok in cmd for tok in (";", "|", "||", "&&", "$(", "`", ">", "<", "\n")):
                findings.append({
                    "rule_id": "GL-007", "severity": "CRITICAL",
                    "section": sec,
                    "message": f"[{sec}] command contains shell metacharacters ('{cmd}'); avoid shell chaining in AMP probes.",
                })

    # GL-008: SSL verification disabled in exporters
    for sec in cp.sections():
        for key in ("ssl_verify", "verify_ssl", "tls_verify"):
            if cp.has_option(sec, key) and cp.get(sec, key).strip().lower() in {"false", "0", "no", "off"}:
                findings.append({
                    "rule_id": "GL-008", "severity": "HIGH",
                    "section": sec,
                    "message": f"[{sec}] {key}=false disables TLS certificate verification.",
                })

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}


def _self_test() -> None:
    vuln_conf = """
[global]
check_update=true

[passwords]
default=$notahash

[outputs]
bind_address="[::]"
cors_origins=*

[influxdb2]
host=metrics.corp.example.com
protocol=http
token=changeme
ssl_verify=0

[amp_custom]
enable=true
command=ps aux > /tmp/out
"""
    res_v = audit_glances(vuln_conf)
    rule_ids = {f["rule_id"] for f in res_v["findings"]}
    expected = {"GL-001", "GL-002", "GL-003", "GL-004", "GL-005", "GL-006", "GL-007", "GL-008"}
    assert expected.issubset(rule_ids), f"Missing rules: {expected - rule_ids}"
    assert res_v["score"] == 0

    hardened_conf = """
[global]
check_update=false

[passwords]
default=$pbkdf2-sha256$29000$abcdef0123456789$fedcba9876543210abcdef0123456789

[outputs]
bind_address=127.0.0.1
cors_origins=https://ops.corp.example.com

[influxdb2]
host=metrics.corp.example.com
protocol=https
token=${INFLUXDB_TOKEN}
ssl_verify=true

[amp_nginx]
enable=true
command=nginx
"""
    res_h = audit_glances(hardened_conf)
    assert res_h["findings_count"] == 0, f"False positives: {res_h['findings']}"
    assert res_h["score"] == 100
    res_bad = audit_glances("not valid ini without section")
    assert res_bad["findings"][0]["rule_id"] == "GL-000"
    print(f"GLANCES AUDITOR SELF-TEST PASS: vuln_rules={len(rule_ids)}/8, hardened_fp=0, ini_error_handled=True")


if __name__ == "__main__":
    if len(sys.argv) == 1 or sys.argv[1] == "--self-test":
        _self_test()
    else:
        out = audit_glances(Path(sys.argv[1]).read_text(encoding="utf-8"))
        print(json.dumps(out, indent=2, ensure_ascii=False))
