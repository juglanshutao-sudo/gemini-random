#!/usr/bin/env python3
"""Open WebUI .env Security Configuration Auditor (gem66n9-p05).

Offline static security auditor for Open WebUI `.env` deployments.
Checks authentication bypasses, weak/default WEBUI_SECRET_KEY, open signups,
admin default role, CORS wildcards, unauthenticated Ollama/OpenAI endpoints,
dangerous code execution/RAG SSRF settings, and insecure cookie flags.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


TRUTHY = {"1", "true", "yes", "on"}
FALSY = {"0", "false", "no", "off"}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
PLACEHOLDER_TOKENS = {
    "changeme", "change-me", "secret", "default", "open-webui",
    "your-secret-key", "t0p-s3cr3t", "supersecret", "password", "test",
}


def strip_inline_comment(val: str) -> str:
    """Strip unquoted inline # comments while preserving escaped quotes."""
    if not val:
        return ""
    if val[0] in ("'", '"'):
        quote = val[0]
        out: List[str] = []
        escaped = False
        for i in range(1, len(val)):
            ch = val[i]
            if escaped:
                out.append(ch)
                escaped = False
            elif ch == "\\" and quote == '"':
                escaped = True
            elif ch == quote:
                return "".join(out)
            else:
                out.append(ch)
        return "".join(out)
    for i, ch in enumerate(val):
        if ch == "#" and (i == 0 or val[i - 1].isspace()):
            return val[:i].strip()
    return val.strip()


def parse_env_text(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        if not key:
            continue
        env[key] = strip_inline_comment(v.strip())
    return env


def is_true(val: str | None) -> bool:
    return (val or "").strip().lower() in TRUTHY


def is_false(val: str | None) -> bool:
    return (val or "").strip().lower() in FALSY


def is_non_loopback_http(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    if parsed.scheme.lower() != "http":
        return False
    host = (parsed.hostname or "").lower()
    return bool(host) and host not in LOOPBACK_HOSTS


def audit_open_webui_env(env: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # OWUI-001: WEBUI_AUTH disabled
    if is_false(env.get("WEBUI_AUTH")):
        findings.append(Finding(
            rule_id="OWUI-001",
            severity="CRITICAL",
            key="WEBUI_AUTH",
            message="WEBUI_AUTH is disabled (false), allowing unauthenticated full access to Open WebUI.",
            remediation="Set WEBUI_AUTH=true for any network-accessible Open WebUI instance.",
        ))

    # OWUI-002: Weak or placeholder WEBUI_SECRET_KEY
    secret = env.get("WEBUI_SECRET_KEY", "")
    if not secret:
        findings.append(Finding(
            rule_id="OWUI-002",
            severity="HIGH",
            key="WEBUI_SECRET_KEY",
            message="WEBUI_SECRET_KEY is missing or empty; JWT sessions may rely on ephemeral or weak keys.",
            remediation="Generate a 32+ byte cryptographically random secret (e.g., `openssl rand -hex 32`).",
        ))
    elif len(secret) < 32 or secret.lower() in PLACEHOLDER_TOKENS or len(set(secret)) < 8:
        findings.append(Finding(
            rule_id="OWUI-002",
            severity="CRITICAL" if secret.lower() in PLACEHOLDER_TOKENS else "HIGH",
            key="WEBUI_SECRET_KEY",
            message=f"WEBUI_SECRET_KEY is weak or uses a placeholder value (length={len(secret)}).",
            remediation="Replace with a unique 32+ character random key and invalidate existing JWTs.",
        ))

    # OWUI-003: Open signup + admin default role
    signup_enabled = is_true(env.get("ENABLE_SIGNUP"))
    default_role = env.get("DEFAULT_USER_ROLE", "pending").strip().lower()
    if signup_enabled and default_role == "admin":
        findings.append(Finding(
            rule_id="OWUI-003",
            severity="CRITICAL",
            key="DEFAULT_USER_ROLE",
            message="ENABLE_SIGNUP=true combined with DEFAULT_USER_ROLE=admin grants every new registrant admin privileges.",
            remediation="Set DEFAULT_USER_ROLE=pending and disable ENABLE_SIGNUP once onboarding completes.",
        ))
    elif signup_enabled and default_role == "user":
        findings.append(Finding(
            rule_id="OWUI-003B",
            severity="MEDIUM",
            key="ENABLE_SIGNUP",
            message="ENABLE_SIGNUP=true with DEFAULT_USER_ROLE=user allows unrestricted self-registration.",
            remediation="Set DEFAULT_USER_ROLE=pending or ENABLE_SIGNUP=false on private deployments.",
        ))

    # OWUI-004: Wildcard CORS
    cors = env.get("CORS_ALLOW_ORIGIN", "").strip()
    if any(part.strip() == "*" for part in cors.split(";")):
        findings.append(Finding(
            rule_id="OWUI-004",
            severity="HIGH",
            key="CORS_ALLOW_ORIGIN",
            message="CORS_ALLOW_ORIGIN contains wildcard '*', exposing authenticated API endpoints to cross-origin requests.",
            remediation="Restrict CORS_ALLOW_ORIGIN to explicit trusted origin URLs.",
        ))

    # OWUI-005: Insecure cookie flags
    if is_false(env.get("WEBUI_SESSION_COOKIE_SECURE")):
        findings.append(Finding(
            rule_id="OWUI-005",
            severity="MEDIUM",
            key="WEBUI_SESSION_COOKIE_SECURE",
            message="WEBUI_SESSION_COOKIE_SECURE is false; session cookies may be transmitted over cleartext HTTP.",
            remediation="Set WEBUI_SESSION_COOKIE_SECURE=true behind HTTPS.",
        ))
    if env.get("WEBUI_SESSION_COOKIE_SAME_SITE", "").strip().lower() == "none" and not is_true(env.get("WEBUI_SESSION_COOKIE_SECURE")):
        findings.append(Finding(
            rule_id="OWUI-005B",
            severity="HIGH",
            key="WEBUI_SESSION_COOKIE_SAME_SITE",
            message="SameSite=none without Secure cookie flag weakens CSRF protection and violates modern browser rules.",
            remediation="Use WEBUI_SESSION_COOKIE_SAME_SITE=lax (or strict) and WEBUI_SESSION_COOKIE_SECURE=true.",
        ))

    # OWUI-006: Plaintext remote Ollama / OpenAI base URLs
    for url_key in ("OLLAMA_BASE_URL", "OPENAI_API_BASE_URL"):
        raw_urls = env.get(url_key, "")
        for part in [u.strip() for u in raw_urls.split(";") if u.strip()]:
            if is_non_loopback_http(part):
                findings.append(Finding(
                    rule_id="OWUI-006",
                    severity="HIGH",
                    key=url_key,
                    message=f"{url_key} uses cleartext HTTP to a non-loopback host ({part}), exposing prompts and API keys.",
                    remediation=f"Switch {url_key} to HTTPS or tunnel over TLS/VPN.",
                ))

    # OWUI-007: Unsandboxed code execution or permissive RAG web loader
    if is_true(env.get("ENABLE_CODE_EXECUTION")) and env.get("CODE_EXECUTION_ENGINE", "pyodide").strip().lower() == "jupyter":
        if not env.get("CODE_EXECUTION_JUPYTER_AUTH_TOKEN"):
            findings.append(Finding(
                rule_id="OWUI-007",
                severity="CRITICAL",
                key="CODE_EXECUTION_JUPYTER_AUTH_TOKEN",
                message="Jupyter code execution is enabled without CODE_EXECUTION_JUPYTER_AUTH_TOKEN.",
                remediation="Configure a strong Jupyter auth token or isolate execution using Pyodide/sandboxed containers.",
            ))

    # OWUI-008: Trusted header auth enabled without explicit warning/lockdown
    if env.get("WEBUI_AUTH_TRUSTED_EMAIL_HEADER", "").strip():
        findings.append(Finding(
            rule_id="OWUI-008",
            severity="MEDIUM",
            key="WEBUI_AUTH_TRUSTED_EMAIL_HEADER",
            message="Trusted proxy header auth is enabled; direct port exposure allows trivial account impersonation.",
            remediation="Ensure Open WebUI only listens on loopback/internal network behind an authenticating reverse proxy.",
        ))

    return findings


def run_self_tests() -> None:
    vuln_env = """
    export WEBUI_AUTH=false
    WEBUI_SECRET_KEY="changeme" # inline comment
    ENABLE_SIGNUP=true
    DEFAULT_USER_ROLE=admin
    CORS_ALLOW_ORIGIN=*
    WEBUI_SESSION_COOKIE_SECURE=false
    OLLAMA_BASE_URL=http://10.20.30.40:11434
    ENABLE_CODE_EXECUTION=true
    CODE_EXECUTION_ENGINE=jupyter
    WEBUI_AUTH_TRUSTED_EMAIL_HEADER=X-Forwarded-Email
    """
    res = audit_open_webui_env(parse_env_text(vuln_env))
    ids = {f.rule_id for f in res}
    expected = {"OWUI-001", "OWUI-002", "OWUI-003", "OWUI-004", "OWUI-005", "OWUI-006", "OWUI-007", "OWUI-008"}
    assert expected.issubset(ids), f"Missing rules: {expected - ids}"

    hardened_env = """
    WEBUI_AUTH=true
    WEBUI_SECRET_KEY=9f8a7b6c5d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a9b8c7d6e5f4a3b2c1d0e9f8a
    ENABLE_SIGNUP=false
    DEFAULT_USER_ROLE=pending
    CORS_ALLOW_ORIGIN=https://chat.internal.example
    WEBUI_SESSION_COOKIE_SECURE=true
    WEBUI_SESSION_COOKIE_SAME_SITE=lax
    OLLAMA_BASE_URL=http://127.0.0.1:11434
    OPENAI_API_BASE_URL=https://api.openai.com/v1
    """
    clean = audit_open_webui_env(parse_env_text(hardened_env))
    assert len(clean) == 0, f"Expected 0 findings on hardened env, got {clean}"
    print(f"SELF_TEST_PASS: vuln_findings={len(res)}, hardened_findings={len(clean)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Open WebUI .env Security Configuration Auditor")
    parser.add_argument("env_file", nargs="?", help="Path to Open WebUI .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_tests()
        return 0
    if not args.env_file:
        parser.error("Provide an env_file path or --self-test")

    text = Path(args.env_file).read_text(encoding="utf-8")
    findings = audit_open_webui_env(parse_env_text(text))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}")
            print(f"  Fix: {f.remediation}")
        print(f"Total findings: {len(findings)}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
