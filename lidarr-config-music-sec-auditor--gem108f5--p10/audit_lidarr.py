#!/usr/bin/env python3
"""
Lidarr Self-Hosted Music Management Service config.xml Security Auditor
Batch 108 (20270102-gem-108f5) — P10
Audits Lidarr config.xml against authentication, TLS, API key, logging, and container hardening rules.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
HEX32_RE = re.compile(r"^[0-9a-fA-F]{32,}$")


def _get(root: ET.Element, tag: str, default: str = "") -> str:
    el = root.find(tag)
    return (el.text or "").strip() if el is not None else default


def _add(findings: list[dict[str, Any]], rule_id: str, severity: str, title: str, detail: str, remediation: str) -> None:
    findings.append(
        {
            "rule_id": rule_id,
            "severity": severity,
            "title": title,
            "detail": detail,
            "remediation": remediation,
        }
    )


def audit_config_xml(xml_text: str) -> dict[str, Any]:
    root = ET.fromstring(xml_text)
    findings: list[dict[str, Any]] = []

    auth_method = _get(root, "AuthenticationMethod", "None")
    auth_required = _get(root, "AuthenticationRequired", "Enabled")
    api_key = _get(root, "ApiKey", "")
    bind_addr = _get(root, "BindAddress", "*")
    enable_ssl = _get(root, "EnableSsl", "False").lower() == "true"
    port = _get(root, "Port", "8686")
    ssl_port = _get(root, "SslPort", "6868")
    ssl_cert_path = _get(root, "SslCertPath", "")
    ssl_cert_pw = _get(root, "SslCertPassword", "")
    log_level = _get(root, "LogLevel", "info").lower()
    analytics = _get(root, "AnalyticsEnabled", "True").lower() == "true"
    launch_browser = _get(root, "LaunchBrowser", "True").lower() == "true"
    url_base = _get(root, "UrlBase", "")

    # LID-001: AuthenticationMethod None
    if auth_method.lower() == "none" or not auth_method:
        _add(
            findings,
            "LID-001",
            "CRITICAL",
            "Authentication Completely Disabled",
            "AuthenticationMethod is set to 'None', exposing Lidarr's web UI and media management APIs without login.",
            "Set AuthenticationMethod to 'Forms' or 'External' (behind an authenticating reverse proxy).",
        )

    # LID-002: DisabledForLocalAddresses with wildcard bind
    if auth_required.lower() == "disabledforlocaladdresses" and bind_addr in {"*", "0.0.0.0", "::"}:
        _add(
            findings,
            "LID-002",
            "HIGH",
            "Authentication Bypassed for Local Addresses on Wildcard Bind",
            f"AuthenticationRequired=DisabledForLocalAddresses while BindAddress='{bind_addr}' can bypass login behind Docker/NAT reverse proxies.",
            "Set AuthenticationRequired=Enabled unless strict loopback binding (127.0.0.1) is enforced.",
        )

    # LID-003: Weak or missing ApiKey
    if not HEX32_RE.match(api_key):
        _add(
            findings,
            "LID-003",
            "HIGH",
            "Weak, Missing, or Non-Standard Lidarr ApiKey",
            f"ApiKey does not match >=32-character hex token format (length={len(api_key)}).",
            "Regenerate a 32-character hexadecimal API key in Lidarr Settings -> General.",
        )

    # LID-004: Unencrypted HTTP on all interfaces
    if not enable_ssl and bind_addr in {"*", "0.0.0.0", "::"}:
        _add(
            findings,
            "LID-004",
            "MEDIUM",
            "Plaintext HTTP Bound to All Interfaces",
            f"EnableSsl=False while BindAddress='{bind_addr}'; credentials and API keys travel unencrypted unless isolated behind a TLS reverse proxy.",
            "Bind to 127.0.0.1 behind an HTTPS reverse proxy or enable native TLS (EnableSsl=True).",
        )

    # LID-005: SSL certificate/port misconfiguration
    if enable_ssl:
        if ssl_port == port:
            _add(
                findings,
                "LID-005",
                "HIGH",
                "SSL Port Collides with HTTP Port",
                f"SslPort ({ssl_port}) equals Port ({port}), breaking TLS listener startup.",
                "Assign distinct ports for Port (e.g., 8686) and SslPort (e.g., 6868).",
            )
        if not ssl_cert_path:
            _add(
                findings,
                "LID-005",
                "HIGH",
                "EnableSsl True Without SslCertPath",
                "EnableSsl is True but SslCertPath is empty.",
                "Provide a valid PKCS#12 (.pfx) certificate path in SslCertPath.",
            )
        elif not ssl_cert_pw:
            _add(
                findings,
                "LID-005",
                "LOW",
                "Empty SslCertPassword on PKCS#12 Certificate",
                "SslCertPath is configured with an empty SslCertPassword.",
                "Protect the .pfx certificate bundle with a password and restrict file permissions to 0600.",
            )

    # LID-006: Verbose debug/trace logging
    if log_level in {"debug", "trace"}:
        _add(
            findings,
            "LID-006",
            "MEDIUM",
            "Verbose Debug/Trace Logging Enabled",
            f"LogLevel='{log_level}' can write indexer API keys, download client credentials, and tokens to log files.",
            "Set LogLevel to 'info' or 'warn' in production.",
        )

    # LID-007: Analytics telemetry
    if analytics:
        _add(
            findings,
            "LID-007",
            "LOW",
            "External Analytics Telemetry Enabled",
            "AnalyticsEnabled=True sends instance telemetry externally.",
            "Set AnalyticsEnabled=False for privacy-hardened self-hosted deployments.",
        )

    # LID-008: Headless LaunchBrowser & UrlBase formatting
    if launch_browser:
        _add(
            findings,
            "LID-008",
            "LOW",
            "LaunchBrowser Enabled on Server Deployment",
            "LaunchBrowser=True attempts to spawn a browser process on startup.",
            "Set LaunchBrowser=False for server/Docker deployments.",
        )
    if url_base and not url_base.startswith("/"):
        _add(
            findings,
            "LID-008",
            "MEDIUM",
            "Malformed UrlBase Missing Leading Slash",
            f"UrlBase='{url_base}' does not start with '/', which can break reverse-proxy routing.",
            "Prefix UrlBase with '/' (e.g. '/lidarr').",
        )

    penalty = sum(SEVERITY_PENALTY.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - penalty)
    counts = {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    return {
        "auditor": "lidarr-config-music-sec-auditor",
        "score": score,
        "status": "PASS" if score >= 85 and counts["CRITICAL"] == 0 and counts["HIGH"] == 0 else "FAIL",
        "counts": counts,
        "findings": findings,
    }


def run_self_test() -> None:
    bad_xml = """<Config>
      <BindAddress>*</BindAddress>
      <Port>8686</Port>
      <SslPort>8686</SslPort>
      <EnableSsl>False</EnableSsl>
      <LaunchBrowser>True</LaunchBrowser>
      <ApiKey>short_key</ApiKey>
      <AuthenticationMethod>None</AuthenticationMethod>
      <AuthenticationRequired>DisabledForLocalAddresses</AuthenticationRequired>
      <LogLevel>trace</LogLevel>
      <AnalyticsEnabled>True</AnalyticsEnabled>
      <UrlBase>lidarr</UrlBase>
    </Config>"""
    res_bad = audit_config_xml(bad_xml)
    ids_bad = {f["rule_id"] for f in res_bad["findings"]}
    expected = {"LID-001", "LID-002", "LID-003", "LID-004", "LID-006", "LID-007", "LID-008"}
    assert expected.issubset(ids_bad), f"Missing rules: {expected - ids_bad}"
    assert res_bad["status"] == "FAIL"

    good_xml = """<Config>
      <BindAddress>127.0.0.1</BindAddress>
      <Port>8686</Port>
      <SslPort>6868</SslPort>
      <EnableSsl>False</EnableSsl>
      <LaunchBrowser>False</LaunchBrowser>
      <ApiKey>a1b2c3d4e5f60718293a4b5c6d7e8f90</ApiKey>
      <AuthenticationMethod>Forms</AuthenticationMethod>
      <AuthenticationRequired>Enabled</AuthenticationRequired>
      <LogLevel>info</LogLevel>
      <AnalyticsEnabled>False</AnalyticsEnabled>
      <UrlBase>/lidarr</UrlBase>
    </Config>"""
    res_good = audit_config_xml(good_xml)
    assert res_good["status"] == "PASS" and res_good["score"] == 100 and len(res_good["findings"]) == 0
    print(f"SELF_TEST_PASS: bad_findings={len(res_bad['findings'])}, bad_score={res_bad['score']}, good_score={res_good['score']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit Lidarr config.xml for security misconfigurations.")
    ap.add_argument("--config", type=Path, help="Path to Lidarr config.xml")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test suite")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.config:
        ap.error("--config is required unless --self-test is passed")

    report = audit_config_xml(args.config.read_text(encoding="utf-8"))
    if args.as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"[Lidarr Audit] Score: {report['score']}/100 ({report['status']}) | Counts: {report['counts']}")
        for f in report["findings"]:
            print(f" - [{f['severity']}] {f['rule_id']} {f['title']}: {f['detail']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
