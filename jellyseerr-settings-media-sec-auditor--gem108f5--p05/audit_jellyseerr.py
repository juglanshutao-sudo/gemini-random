#!/usr/bin/env python3
"""
Jellyseerr Self-Hosted Media Request Service Security Configuration Auditor
Batch 108 (20270102-gem-108f5) — P05
Audits Jellyseerr settings.json (and optional .env) against security hardening rules.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
ADMIN_PERMISSION_BIT = 2  # Jellyseerr/Overseerr Permission.ADMIN = 2
PLACEHOLDER_RE = re.compile(
    r"^(change.?me|replace.?me|your.?api.?key|secret|test|admin|123456|example|placeholder|none|null)$",
    re.IGNORECASE,
)


def _is_local_host(host: str) -> bool:
    if not host:
        return False
    h = host.strip().lower().strip("[]")
    if h in {"localhost", "127.0.0.1", "::1", "jellyseerr", "radarr", "sonarr", "jellyfin", "plex"}:
        return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_loopback or ip.is_private
    except ValueError:
        return False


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


def audit_settings(data: dict[str, Any], env_map: dict[str, str] | None = None) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    main = data.get("main", {}) if isinstance(data.get("main"), dict) else {}
    notifications = data.get("notifications", {}) if isinstance(data.get("notifications"), dict) else {}
    agents = notifications.get("agents", {}) if isinstance(notifications.get("agents"), dict) else {}

    # JLY-001: API Key strength
    api_key = str(main.get("apiKey", "") or "").strip()
    if not api_key or len(api_key) < 32 or PLACEHOLDER_RE.match(api_key):
        _add(
            findings,
            "JLY-001",
            "CRITICAL",
            "Weak or Missing Jellyseerr API Key",
            f"main.apiKey is empty, placeholder, or shorter than 32 characters (length={len(api_key)}).",
            "Regenerate a cryptographically random Base64/hex API key (>= 32 chars) in Settings -> General.",
        )

    # JLY-002: Application URL HTTPS enforcement
    app_url = str(main.get("applicationUrl", "") or "").strip()
    if app_url:
        parsed = urlparse(app_url)
        if parsed.scheme == "http" and not _is_local_host(parsed.hostname or ""):
            _add(
                findings,
                "JLY-002",
                "HIGH",
                "Non-HTTPS Public Application URL",
                f"main.applicationUrl uses unencrypted HTTP on non-local host: {app_url}",
                "Terminate TLS at a reverse proxy and set main.applicationUrl to https://...",
            )
    else:
        _add(
            findings,
            "JLY-002",
            "LOW",
            "Application URL Not Configured",
            "main.applicationUrl is empty; external notification links and OAuth/callback URLs may be ambiguous.",
            "Set main.applicationUrl to your canonical HTTPS external URL.",
        )

    # JLY-003: CSRF protection disabled (especially dangerous with trustProxy)
    csrf = main.get("csrfProtection")
    trust_proxy = bool(main.get("trustProxy", False))
    if csrf is False:
        sev = "CRITICAL" if trust_proxy else "HIGH"
        _add(
            findings,
            "JLY-003",
            sev,
            "CSRF Protection Disabled",
            f"main.csrfProtection is false (trustProxy={trust_proxy}), exposing authenticated session actions to cross-site request forgery.",
            "Enable main.csrfProtection=true and verify reverse proxy X-Forwarded-Proto headers.",
        )

    # JLY-004: Default permissions grant ADMIN bit to new users
    default_perms = main.get("defaultPermissions", 0)
    if isinstance(default_perms, int) and (default_perms & ADMIN_PERMISSION_BIT):
        _add(
            findings,
            "JLY-004",
            "CRITICAL",
            "Default New-User Permissions Include ADMIN Privilege",
            f"main.defaultPermissions={default_perms} has ADMIN bit (0x2) set, granting every newly imported/signed-in user full administrative control.",
            "Remove bit 2 (ADMIN) from main.defaultPermissions; use minimal request-only permissions (e.g. 32).",
        )

    # JLY-005: Upstream Radarr/Sonarr/Jellyfin insecure external HTTP or weak API keys
    for service_key in ("radarr", "sonarr"):
        entries = data.get(service_key, [])
        if not isinstance(entries, list):
            continue
        for idx, item in enumerate(entries):
            if not isinstance(item, dict):
                continue
            host = str(item.get("hostname", "") or "")
            use_ssl = bool(item.get("useSsl", False))
            ext_url = str(item.get("externalUrl", "") or "")
            s_key = str(item.get("apiKey", "") or "").strip()
            if not use_ssl and host and not _is_local_host(host):
                _add(
                    findings,
                    "JLY-005",
                    "HIGH",
                    f"Unencrypted External {service_key.capitalize()} Connection",
                    f"{service_key}[{idx}] connects to non-local host '{host}' with useSsl=false.",
                    f"Enable useSsl=true or route {service_key} traffic over a private LAN/WireGuard network.",
                )
            if ext_url.startswith("http://") and not _is_local_host(urlparse(ext_url).hostname or ""):
                _add(
                    findings,
                    "JLY-005",
                    "MEDIUM",
                    f"Plaintext External URL on {service_key.capitalize()}",
                    f"{service_key}[{idx}].externalUrl uses HTTP: {ext_url}",
                    "Use https:// for public externalUrl links.",
                )
            if len(s_key) < 16 or PLACEHOLDER_RE.match(s_key):
                _add(
                    findings,
                    "JLY-005",
                    "HIGH",
                    f"Weak {service_key.capitalize()} API Key",
                    f"{service_key}[{idx}].apiKey is empty or shorter than 16 characters.",
                    f"Configure a strong API key generated by {service_key.capitalize()}.",
                )

    # JLY-006: Notification agents (Email TLS / self-signed / HTTP webhooks)
    email_cfg = agents.get("email", {}) if isinstance(agents.get("email"), dict) else {}
    if email_cfg.get("enabled"):
        opts = email_cfg.get("options", {}) if isinstance(email_cfg.get("options"), dict) else {}
        if opts.get("allowSelfSigned") is True:
            _add(
                findings,
                "JLY-006",
                "MEDIUM",
                "SMTP Agent Allows Self-Signed Certificates",
                "notifications.agents.email.options.allowSelfSigned is true, disabling TLS certificate verification.",
                "Install a trusted CA certificate and set allowSelfSigned=false.",
            )
        if opts.get("secure") is False and opts.get("requireTls") is not True:
            _add(
                findings,
                "JLY-006",
                "HIGH",
                "SMTP Notification Transport Without Mandatory TLS",
                "Email notifications are enabled with secure=false and requireTls!=true.",
                "Enable secure=true (SMTPS 465) or requireTls=true (STARTTLS 587).",
            )

    webhook_cfg = agents.get("webhook", {}) if isinstance(agents.get("webhook"), dict) else {}
    if webhook_cfg.get("enabled"):
        w_opts = webhook_cfg.get("options", {}) if isinstance(webhook_cfg.get("options"), dict) else {}
        w_url = str(w_opts.get("webhookUrl", "") or "")
        if w_url.startswith("http://") and not _is_local_host(urlparse(w_url).hostname or ""):
            _add(
                findings,
                "JLY-006",
                "HIGH",
                "Unencrypted External Webhook Endpoint",
                f"notifications.agents.webhook.options.webhookUrl uses HTTP on non-local host: {w_url}",
                "Switch webhookUrl to HTTPS to protect authorization headers and payload metadata.",
            )

    # JLY-007: Local login enabled with no password complexity / trustProxy misconfig
    if main.get("localLogin") is True and main.get("newPlexLogin") is True and not main.get("applicationUrl"):
        _add(
            findings,
            "JLY-007",
            "LOW",
            "Dual Authentication Surface Without Canonical Application URL",
            "Both localLogin and external media-server login are enabled while applicationUrl is unset.",
            "Disable localLogin if all users authenticate via Jellyfin/Plex, and set applicationUrl.",
        )

    # JLY-008: Environment variable hygiene (if .env provided)
    if env_map:
        log_level = env_map.get("LOG_LEVEL", "").strip().lower()
        if log_level in {"debug", "verbose", "silly"}:
            _add(
                findings,
                "JLY-008",
                "MEDIUM",
                "Verbose Debug Logging Enabled in Environment",
                f"LOG_LEVEL={log_level} may log sensitive request headers, cookies, or upstream API tokens.",
                "Set LOG_LEVEL=info or warn in production deployments.",
            )
        if env_map.get("NODE_TLS_REJECT_UNAUTHORIZED", "").strip() == "0":
            _add(
                findings,
                "JLY-008",
                "CRITICAL",
                "Global Node.js TLS Certificate Verification Disabled",
                "NODE_TLS_REJECT_UNAUTHORIZED=0 disables TLS certificate validation for all outbound connections.",
                "Remove NODE_TLS_REJECT_UNAUTHORIZED=0 and mount custom CA bundles via NODE_EXTRA_CA_CERTS.",
            )

    penalty = sum(SEVERITY_PENALTY.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - penalty)
    counts = {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    return {
        "auditor": "jellyseerr-settings-media-sec-auditor",
        "score": score,
        "status": "PASS" if score >= 85 and counts["CRITICAL"] == 0 and counts["HIGH"] == 0 else "FAIL",
        "counts": counts,
        "findings": findings,
    }


def parse_env_text(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def run_self_test() -> None:
    insecure_settings = {
        "main": {
            "apiKey": "changeme",
            "applicationUrl": "http://requests.example.com",
            "csrfProtection": False,
            "trustProxy": True,
            "defaultPermissions": 34,  # 32 + 2 (ADMIN)
            "localLogin": True,
            "newPlexLogin": True,
        },
        "radarr": [{"hostname": "radarr.example.com", "useSsl": False, "apiKey": "short", "externalUrl": "http://radarr.example.com"}],
        "notifications": {
            "agents": {
                "email": {"enabled": True, "options": {"secure": False, "requireTls": False, "allowSelfSigned": True}},
                "webhook": {"enabled": True, "options": {"webhookUrl": "http://hooks.example.com/notify"}},
            }
        },
    }
    insecure_env = {"LOG_LEVEL": "debug", "NODE_TLS_REJECT_UNAUTHORIZED": "0"}
    res_bad = audit_settings(insecure_settings, insecure_env)
    ids_bad = {f["rule_id"] for f in res_bad["findings"]}
    expected = {"JLY-001", "JLY-002", "JLY-003", "JLY-004", "JLY-005", "JLY-006", "JLY-008"}
    assert expected.issubset(ids_bad), f"Missing rules: {expected - ids_bad}"
    assert res_bad["status"] == "FAIL" and res_bad["score"] == 0

    hardened_settings = {
        "main": {
            "apiKey": "M7x9K2pL4qR8vT1wY6zB3nC5dF0gH2jK8mN4pQ7rS9tU1vW3",
            "applicationUrl": "https://requests.example.com",
            "csrfProtection": True,
            "trustProxy": True,
            "defaultPermissions": 32,
            "localLogin": False,
            "newPlexLogin": True,
        },
        "radarr": [{"hostname": "192.168.10.20", "useSsl": True, "apiKey": "a1b2c3d4e5f60718293a4b5c6d7e8f90", "externalUrl": "https://radarr.example.com"}],
        "notifications": {
            "agents": {
                "email": {"enabled": True, "options": {"secure": True, "requireTls": True, "allowSelfSigned": False}},
                "webhook": {"enabled": True, "options": {"webhookUrl": "https://hooks.example.com/notify"}},
            }
        },
    }
    hardened_env = {"LOG_LEVEL": "info"}
    res_good = audit_settings(hardened_settings, hardened_env)
    assert res_good["status"] == "PASS" and res_good["score"] == 100 and len(res_good["findings"]) == 0
    print(f"SELF_TEST_PASS: bad_findings={len(res_bad['findings'])}, bad_score={res_bad['score']}, good_score={res_good['score']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit Jellyseerr settings.json and optional .env for security issues.")
    ap.add_argument("--settings", type=Path, help="Path to Jellyseerr settings.json")
    ap.add_argument("--env", type=Path, help="Optional path to .env file")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test suite")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.settings:
        ap.error("--settings is required unless --self-test is passed")

    data = json.loads(args.settings.read_text(encoding="utf-8"))
    env_map = parse_env_text(args.env.read_text(encoding="utf-8")) if args.env else None
    report = audit_settings(data, env_map)
    if args.as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"[Jellyseerr Audit] Score: {report['score']}/100 ({report['status']}) | Counts: {report['counts']}")
        for f in report["findings"]:
            print(f" - [{f['severity']}] {f['rule_id']} {f['title']}: {f['detail']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
