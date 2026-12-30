#!/usr/bin/env python3
"""
Grafana (grafana.ini) Configuration Security Auditor.
Audits grafana.ini for anonymous Admin/Editor access, public sign-up, insecure cookies,
disabled HTML sanitization (XSS), plaintext HTTP protocol, and default admin passwords.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    section: str
    line: int
    key: str
    message: str
    remediation: str


def strip_ini_comment(raw_line: str) -> str:
    in_single = False
    in_double = False
    out = []
    for ch in raw_line:
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch in ("#", ";") and not in_single and not in_double:
            break
        out.append(ch)
    return "".join(out).strip()


def unquote(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


def parse_grafana_ini(content: str) -> Dict[str, Dict[str, Tuple[int, str]]]:
    data: Dict[str, Dict[str, Tuple[int, str]]] = {}
    section = "default"
    for idx, raw in enumerate(content.splitlines(), start=1):
        cleaned = strip_ini_comment(raw)
        if not cleaned:
            continue
        if cleaned.startswith("[") and cleaned.endswith("]"):
            section = cleaned[1:-1].strip().lower()
            data.setdefault(section, {})
            continue
        if "=" in cleaned:
            k, v = cleaned.split("=", 1)
            data.setdefault(section, {})[k.strip().lower()] = (idx, unquote(v.strip()))
    return data


def is_truthy(val: str) -> bool:
    return val.strip().lower() in ("true", "1", "yes", "on")


def is_falsy(val: str) -> bool:
    return val.strip().lower() in ("false", "0", "no", "off")


def audit_grafana_ini(content: str) -> Dict[str, object]:
    cfg = parse_grafana_ini(content)
    findings: List[Finding] = []

    # 1. [auth.anonymous] enabled = true with elevated role
    anon = cfg.get("auth.anonymous", {})
    if "enabled" in anon and is_truthy(anon["enabled"][1]):
        ln = anon["enabled"][0]
        role_ln, role = anon.get("org_role", (ln, "Viewer"))
        if role.lower() in ("admin", "editor"):
            findings.append(
                Finding(
                    rule_id="GRAF-001",
                    severity="CRITICAL",
                    section="auth.anonymous",
                    line=role_ln,
                    key="org_role",
                    message=f"Anonymous authentication is enabled with elevated org_role='{role}'.",
                    remediation="Disable [auth.anonymous] or restrict org_role strictly to Viewer on public dashboards.",
                )
            )
        else:
            findings.append(
                Finding(
                    rule_id="GRAF-001",
                    severity="MEDIUM",
                    section="auth.anonymous",
                    line=ln,
                    key="enabled",
                    message="Anonymous authentication is enabled (Viewer role); ensure no sensitive telemetry is exposed.",
                    remediation="Set '[auth.anonymous] enabled = false' for internal Grafana deployments.",
                )
            )

    # 2. [users] allow_sign_up = true
    users = cfg.get("users", {})
    if "allow_sign_up" in users and is_truthy(users["allow_sign_up"][1]):
        findings.append(
            Finding(
                rule_id="GRAF-002",
                severity="HIGH",
                section="users",
                line=users["allow_sign_up"][0],
                key="allow_sign_up",
                message="Self-service user registration ('allow_sign_up = true') allows arbitrary account creation.",
                remediation="Set 'allow_sign_up = false' under [users].",
            )
        )

    # 3-6. [security] cookie_secure, cookie_samesite, disable_sanitize_html, admin_password
    sec = cfg.get("security", {})
    if "cookie_secure" in sec and is_falsy(sec["cookie_secure"][1]):
        findings.append(
            Finding(
                rule_id="GRAF-003",
                severity="HIGH",
                section="security",
                line=sec["cookie_secure"][0],
                key="cookie_secure",
                message="Session cookies lack the Secure flag ('cookie_secure = false'), risking interception over HTTP.",
                remediation="Set 'cookie_secure = true' under [security] and serve Grafana over HTTPS.",
            )
        )

    if "cookie_samesite" in sec and sec["cookie_samesite"][1].lower() in ("none", "disabled"):
        findings.append(
            Finding(
                rule_id="GRAF-004",
                severity="MEDIUM",
                section="security",
                line=sec["cookie_samesite"][0],
                key="cookie_samesite",
                message=f"Weak cookie_samesite='{sec['cookie_samesite'][1]}' increases CSRF exposure.",
                remediation="Set 'cookie_samesite = lax' or 'strict' under [security].",
            )
        )

    if "disable_sanitize_html" in sec and is_truthy(sec["disable_sanitize_html"][1]):
        findings.append(
            Finding(
                rule_id="GRAF-005",
                severity="CRITICAL",
                section="security",
                line=sec["disable_sanitize_html"][0],
                key="disable_sanitize_html",
                message="HTML sanitization is disabled ('disable_sanitize_html = true'), enabling stored XSS in text panels.",
                remediation="Set 'disable_sanitize_html = false' under [security].",
            )
        )

    if "admin_password" in sec:
        ln, pw = sec["admin_password"]
        if pw.lower() in ("admin", "password", "grafana", "123456", "") or len(pw) < 12:
            findings.append(
                Finding(
                    rule_id="GRAF-006",
                    severity="CRITICAL",
                    section="security",
                    line=ln,
                    key="admin_password",
                    message="Weak or default plaintext admin_password detected in grafana.ini.",
                    remediation="Inject a strong >=16-character secret via GF_SECURITY_ADMIN_PASSWORD or secret manager.",
                )
            )

    # 7. [server] protocol = http
    srv = cfg.get("server", {})
    if "protocol" in srv and srv["protocol"][1].lower() == "http":
        findings.append(
            Finding(
                rule_id="GRAF-007",
                severity="HIGH",
                section="server",
                line=srv["protocol"][0],
                key="protocol",
                message="Grafana server protocol is plaintext 'http'; credentials and dashboards transit unencrypted unless TLS-terminated locally.",
                remediation="Set 'protocol = https' with valid cert_file/cert_key or enforce loopback-only binding behind a TLS reverse proxy.",
            )
        )

    # 8. [security] strict_transport_security disabled
    if "strict_transport_security" in sec and is_falsy(sec["strict_transport_security"][1]):
        findings.append(
            Finding(
                rule_id="GRAF-008",
                severity="LOW",
                section="security",
                line=sec["strict_transport_security"][0],
                key="strict_transport_security",
                message="HSTS ('strict_transport_security') is explicitly disabled.",
                remediation="Enable 'strict_transport_security = true' when serving over HTTPS.",
            )
        )

    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1

    total_keys = sum(len(v) for v in cfg.values())
    return {
        "total_directives": total_keys,
        "finding_count": len(findings),
        "severity_counts": counts,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> int:
    vulnerable = """
    [server]
    protocol = http ; insecure

    [users]
    allow_sign_up = true

    [auth.anonymous]
    enabled = true
    org_role = Admin

    [security]
    admin_password = admin
    cookie_secure = false
    cookie_samesite = none
    disable_sanitize_html = true
    strict_transport_security = false
    """
    res_v = audit_grafana_ini(vulnerable)
    ids = {f["rule_id"] for f in res_v["findings"]}
    expected = {f"GRAF-00{i}" for i in range(1, 9)}
    assert expected == ids, f"Expected {expected}, got {ids}"

    hardened = """
    [server]
    protocol = https

    [users]
    allow_sign_up = false

    [auth.anonymous]
    enabled = false

    [security]
    cookie_secure = true
    cookie_samesite = strict
    disable_sanitize_html = false
    strict_transport_security = true
    """
    res_h = audit_grafana_ini(hardened)
    assert res_h["finding_count"] == 0, f"Hardened grafana.ini failed: {res_h['findings']}"

    print("[PASS] grafana_auditor self-test passed (all 8 rules + hardened grafana.ini verified).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Grafana grafana.ini for security misconfigurations.")
    parser.add_argument("file", nargs="?", help="Path to grafana.ini")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.file:
        parser.error("Provide a grafana.ini path or pass --self-test.")

    report = audit_grafana_ini(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Audited {args.file}: {report['finding_count']} finding(s) across {report['total_directives']} directives.")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ([{f['section']}] line {f['line']}, {f['key']}): {f['message']}")
            print(f"    Fix: {f['remediation']}")
    return 1 if report["severity_counts"]["CRITICAL"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
