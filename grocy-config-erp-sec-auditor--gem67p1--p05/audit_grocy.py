#!/usr/bin/env python3
"""
Grocy ERP Security Configuration Auditor (grocy-config-erp-sec-auditor--gem67p1--p05)
Audits Grocy self-hosted ERP `data/config.php` and `.env` configurations for
authentication bypasses, debug/demo modes, plaintext HTTP/LDAP transport,
reverse-proxy header spoofing, and over-privileged default permissions.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    key: str
    message: str
    remediation: str


def _strip_php_comments(text: str) -> str:
    """Strip /* ... */, // ..., and # ... comments outside PHP string literals."""
    out: List[str] = []
    i = 0
    n = len(text)
    in_quote: Optional[str] = None
    while i < n:
        ch = text[i]
        if in_quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            in_quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        if (ch == "/" and i + 1 < n and text[i + 1] == "/") or ch == "#":
            nl = text.find("\n", i)
            i = n if nl == -1 else nl
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _unquote_value(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        q = val[0]
        inner = val[1:-1]
        if q == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        else:
            inner = inner.replace("\\'", "'").replace("\\\\", "\\")
        return inner
    return val


def parse_dotenv(text: str) -> Dict[str, str]:
    """Parse .env files supporting `export KEY=VAL`, escaped quotes, and trailing ` #` comments."""
    cfg: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, rhs = line.split("=", 1)
        key = key.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key):
            continue
        rhs = rhs.strip()
        if rhs and rhs[0] in ("'", '"'):
            q = rhs[0]
            buf: List[str] = []
            i = 1
            while i < len(rhs):
                ch = rhs[i]
                if ch == "\\" and i + 1 < len(rhs):
                    buf.append(rhs[i + 1])
                    i += 2
                    continue
                if ch == q:
                    break
                buf.append(ch)
                i += 1
            val = "".join(buf)
        else:
            val = re.split(r"\s+#", rhs, maxsplit=1)[0].strip()
        # Normalize GROCY_ prefix so rules work uniformly across PHP and .env
        norm_key = key[6:] if key.startswith("GROCY_") else key
        cfg[norm_key] = val
    return cfg


def parse_grocy_php(text: str) -> Dict[str, str]:
    """Parse Grocy `data/config.php` Setting('KEY', value); statements."""
    cleaned = _strip_php_comments(text)
    cfg: Dict[str, str] = {}
    pattern = re.compile(
        r"Setting\s*\(\s*(['\"])([A-Za-z0-9_]+)\1\s*,\s*(.*?)\s*\)\s*;",
        re.DOTALL,
    )
    for m in pattern.finditer(cleaned):
        key = m.group(2).strip()
        raw_val = m.group(3).strip()
        cfg[key] = _unquote_value(raw_val)
    return cfg


def parse_config(text: str, filename: str = "") -> Dict[str, str]:
    cleaned = _strip_php_comments(text)
    if filename.endswith(".php") or "<?php" in text or "Setting(" in cleaned:
        return parse_grocy_php(text)
    return parse_dotenv(text)


def _is_truthy(val: Optional[str]) -> bool:
    if val is None:
        return False
    return val.strip().lower() in ("true", "1", "yes", "on")


def _is_local_host(host: Optional[str]) -> bool:
    if not host:
        return True
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or h.endswith(".local")


def audit_config(cfg: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # GROCY-001: Authentication disabled
    if _is_truthy(cfg.get("DISABLE_AUTH")):
        findings.append(
            Finding(
                rule_id="GROCY-001",
                severity="CRITICAL",
                key="DISABLE_AUTH",
                message="DISABLE_AUTH is enabled; all Grocy endpoints and inventory data are accessible without login.",
                remediation="Set Setting('DISABLE_AUTH', false); and enforce user authentication or an authenticating reverse proxy.",
            )
        )

    # GROCY-002: DemoUserAuthMiddleware in production
    auth_class = cfg.get("AUTH_CLASS", "")
    if "demouserauthmiddleware" in auth_class.lower():
        findings.append(
            Finding(
                rule_id="GROCY-002",
                severity="CRITICAL",
                key="AUTH_CLASS",
                message=f"AUTH_CLASS uses {auth_class}, which auto-authenticates every visitor as the demo user.",
                remediation="Switch AUTH_CLASS to 'Grocy\\Middleware\\DefaultAuthMiddleware' or a hardened LDAP/ReverseProxy middleware.",
            )
        )

    # GROCY-003: Non-production MODE
    mode = cfg.get("MODE", "production").strip().lower()
    if mode in ("dev", "demo", "prerelease"):
        findings.append(
            Finding(
                rule_id="GROCY-003",
                severity="HIGH",
                key="MODE",
                message=f"MODE is set to '{mode}', which exposes verbose error traces or resets/exposes demo data.",
                remediation="Set Setting('MODE', 'production'); for production deployments.",
            )
        )

    # GROCY-004: Plaintext HTTP or scheme-less BASE_URL on non-localhost
    base_url = cfg.get("BASE_URL", "").strip()
    if base_url and not base_url.startswith("/"):
        try:
            parsed = urlparse(base_url)
            scheme = parsed.scheme.lower()
            if scheme == "http" and not _is_local_host(parsed.hostname):
                findings.append(
                    Finding(
                        rule_id="GROCY-004",
                        severity="HIGH",
                        key="BASE_URL",
                        message=f"BASE_URL '{base_url}' uses plaintext HTTP on a non-local host, exposing session cookies and API keys.",
                        remediation="Serve Grocy over HTTPS and update BASE_URL to 'https://...'.",
                    )
                )
            elif scheme not in ("https", "http"):
                findings.append(
                    Finding(
                        rule_id="GROCY-004",
                        severity="MEDIUM",
                        key="BASE_URL",
                        message=f"BASE_URL '{base_url}' lacks an explicit https:// scheme or leading '/'.",
                        remediation="Set BASE_URL to an explicit 'https://...' origin or a relative path starting with '/'.",
                    )
                )
        except ValueError:
            findings.append(
                Finding(
                    rule_id="GROCY-004",
                    severity="MEDIUM",
                    key="BASE_URL",
                    message=f"BASE_URL '{base_url}' is malformed and could not be parsed safely.",
                    remediation="Provide a valid URL (e.g., 'https://grocy.example.com') or relative '/'.",
                )
            )

    # GROCY-005: ReverseProxyAuthMiddleware header spoofing risk
    if "ReverseProxyAuthMiddleware" in auth_class:
        use_env = _is_truthy(cfg.get("REVERSE_PROXY_AUTH_USE_ENV"))
        hdr = cfg.get("REVERSE_PROXY_AUTH_HEADER", "REMOTE_USER").strip()
        if not use_env:
            findings.append(
                Finding(
                    rule_id="GROCY-005",
                    severity="HIGH",
                    key="REVERSE_PROXY_AUTH_HEADER",
                    message=f"ReverseProxyAuthMiddleware trusts HTTP header '{hdr}' with REVERSE_PROXY_AUTH_USE_ENV disabled; direct client requests can spoof it if Grocy is reachable bypassing the proxy.",
                    remediation="Prefer REVERSE_PROXY_AUTH_USE_ENV=true (server-set CGI/FastCGI env) and block direct network access to Grocy outside the trusted reverse proxy.",
                )
            )

    # GROCY-006: DEFAULT_PERMISSIONS includes ADMIN
    default_perms = cfg.get("DEFAULT_PERMISSIONS", "")
    if re.search(r"\bADMIN\b", default_perms.upper()):
        findings.append(
            Finding(
                rule_id="GROCY-006",
                severity="HIGH",
                key="DEFAULT_PERMISSIONS",
                message=f"DEFAULT_PERMISSIONS ('{default_perms}') grants ADMIN privileges automatically to newly created users.",
                remediation="Restrict DEFAULT_PERMISSIONS to minimal operational roles (e.g., ['STOCK', 'SHOPPINGLIST']) instead of ADMIN.",
            )
        )

    # GROCY-007: Cleartext LDAP transport
    ldap_addr = cfg.get("LDAP_ADDRESS", "").strip()
    if ldap_addr:
        try:
            lp = urlparse(ldap_addr)
            if lp.scheme.lower() == "ldap" and not _is_local_host(lp.hostname):
                findings.append(
                    Finding(
                        rule_id="GROCY-007",
                        severity="HIGH",
                        key="LDAP_ADDRESS",
                        message=f"LDAP_ADDRESS '{ldap_addr}' uses unencrypted ldap:// over the network, exposing bind and user credentials.",
                        remediation="Use 'ldaps://' (TLS on port 636) with certificate verification.",
                    )
                )
        except ValueError:
            findings.append(
                Finding(
                    rule_id="GROCY-007",
                    severity="MEDIUM",
                    key="LDAP_ADDRESS",
                    message=f"LDAP_ADDRESS '{ldap_addr}' is malformed.",
                    remediation="Set LDAP_ADDRESS to a valid 'ldaps://host:636' URI.",
                )
            )

    # GROCY-008: Weak or default LDAP_BIND_PW
    ldap_pw = cfg.get("LDAP_BIND_PW", "")
    if ldap_pw and (len(ldap_pw) < 12 or ldap_pw.lower() in ("password", "admin", "secret", "changeme", "grocy")):
        findings.append(
            Finding(
                rule_id="GROCY-008",
                severity="HIGH",
                key="LDAP_BIND_PW",
                message="LDAP_BIND_PW is weak or uses a common placeholder value (<12 chars or dictionary word).",
                remediation="Use a dedicated low-privilege LDAP bind account with a >=16-character random password.",
            )
        )

    # GROCY-009: Public calendar sharing enabled
    if _is_truthy(cfg.get("CALENDAR_SHARING_ENABLED")):
        findings.append(
            Finding(
                rule_id="GROCY-009",
                severity="MEDIUM",
                key="CALENDAR_SHARING_ENABLED",
                message="CALENDAR_SHARING_ENABLED is true, exposing Grocy calendar/chore schedules via unauthenticated iCal URLs.",
                remediation="Disable CALENDAR_SHARING_ENABLED unless explicitly required, and rotate sharing tokens periodically.",
            )
        )

    # GROCY-010: Hardcoded API key or default demo flag
    if _is_truthy(cfg.get("DEMO_MODE")):
        findings.append(
            Finding(
                rule_id="GROCY-010",
                severity="MEDIUM",
                key="DEMO_MODE",
                message="DEMO_MODE is enabled, altering authentication and data persistence behavior.",
                remediation="Set DEMO_MODE to false in production.",
            )
        )

    return findings


def compute_score(findings: List[Finding]) -> Tuple[int, str]:
    penalties = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 7, "LOW": 3}
    score = max(0, 100 - sum(penalties.get(f.severity, 5) for f in findings))
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 55 else "D" if score >= 35 else "F"
    return score, grade


def run_self_test() -> int:
    insecure_php = """<?php
    // Commented out safe setting should be ignored: Setting('DISABLE_AUTH', false);
    /* Block comment: Setting('MODE', 'production'); */
    Setting('DISABLE_AUTH', true);
    Setting('MODE', 'dev');
    Setting('BASE_URL', 'http://grocy.corp.example.com');
    Setting('AUTH_CLASS', 'Grocy\\Middleware\\DemoUserAuthMiddleware');
    Setting('DEFAULT_PERMISSIONS', ['ADMIN']);
    Setting('LDAP_ADDRESS', 'ldap://ldap.corp.example.com:389');
    Setting('LDAP_BIND_PW', 'password');
    Setting('CALENDAR_SHARING_ENABLED', true);
    """
    cfg_bad = parse_config(insecure_php, "config.php")
    f_bad = audit_config(cfg_bad)
    ids_bad = {f.rule_id for f in f_bad}
    expected_bad = {"GROCY-001", "GROCY-002", "GROCY-003", "GROCY-004", "GROCY-006", "GROCY-007", "GROCY-008", "GROCY-009"}
    assert expected_bad.issubset(ids_bad), f"Missing rules: {expected_bad - ids_bad}"

    proxy_env = """
    export GROCY_MODE="production" # prod mode
    GROCY_DISABLE_AUTH=false
    GROCY_BASE_URL="https://grocy.example.com"
    GROCY_AUTH_CLASS="Grocy\\Middleware\\ReverseProxyAuthMiddleware"
    GROCY_REVERSE_PROXY_AUTH_HEADER="X-Auth-User"
    GROCY_REVERSE_PROXY_AUTH_USE_ENV=false
    """
    cfg_proxy = parse_config(proxy_env, ".env")
    f_proxy = audit_config(cfg_proxy)
    assert [f.rule_id for f in f_proxy] == ["GROCY-005"], f"Unexpected proxy findings: {f_proxy}"

    hardened_php = """<?php
    Setting('MODE', 'production');
    Setting('DISABLE_AUTH', false);
    Setting('BASE_URL', 'https://grocy.example.com');
    Setting('AUTH_CLASS', 'Grocy\\Middleware\\DefaultAuthMiddleware');
    Setting('DEFAULT_PERMISSIONS', ['STOCK', 'SHOPPINGLIST']);
    Setting('LDAP_ADDRESS', 'ldaps://ldap.example.com:636');
    Setting('LDAP_BIND_PW', 'S3cur3!R4nd0mBindP@ssw0rd');
    Setting('CALENDAR_SHARING_ENABLED', false);
    """
    f_good = audit_config(parse_config(hardened_php, "config.php"))
    assert len(f_good) == 0, f"Hardened config flagged: {f_good}"

    # Malformed URL safety check
    f_mal = audit_config({"BASE_URL": "http://[bad-ipv6"})
    assert any(f.rule_id == "GROCY-004" for f in f_mal)

    print(f"SELF-TEST PASS: insecure={len(f_bad)} findings, proxy={len(f_proxy)}, hardened={len(f_good)}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Grocy ERP config.php / .env security auditor")
    parser.add_argument("--config", type=Path, help="Path to Grocy config.php or .env")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any HIGH/CRITICAL finding exists")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()
    if not args.config:
        parser.error("Provide --config <path> or --self-test")

    text = args.config.read_text(encoding="utf-8", errors="replace")
    cfg = parse_config(text, args.config.name)
    findings = audit_config(cfg)
    score, grade = compute_score(findings)

    if args.format == "json":
        print(json.dumps({"score": score, "grade": grade, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Grocy Security Audit — Score: {score}/100 (Grade {grade}) | Findings: {len(findings)}")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}\n  -> Fix: {f.remediation}")

    if args.strict and any(f.severity in ("CRITICAL", "HIGH") for f in findings):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
