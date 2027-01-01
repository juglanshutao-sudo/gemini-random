#!/usr/bin/env python3
"""Homepage (gethomepage/homepage) settings.yaml & .env Offline Security Auditor."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}
WEAK_SECRETS = {
    "changeme", "secret", "password", "admin", "123456", "test",
    "your_api_key", "replace_me", "token", "homepage", "default",
}


def strip_inline_comment(val: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(val):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_double:
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or val[idx - 1].isspace():
                return val[:idx].strip()
    return val.strip()


def unquote(val: str) -> str:
    val = strip_inline_comment(val)
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        return val[1:-1]
    return val


def parse_dotenv(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = unquote(v.strip())
    return env


def parse_simple_yaml(text: str) -> list[tuple[str, str, int]]:
    """Lightweight indentation-aware YAML key-value extractor (zero external deps)."""
    items: list[tuple[str, str, int]] = []
    stack: list[tuple[int, str]] = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        stripped = raw.lstrip(" ")
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(stripped)
        if stripped.startswith("- "):
            stripped = stripped[2:].strip()
            indent += 2
        if ":" not in stripped:
            continue
        key, rest = stripped.split(":", 1)
        key = key.strip().strip('"').strip("'")
        val = unquote(rest.strip())
        while stack and stack[-1][0] >= indent:
            stack.pop()
        path = ".".join([k for _, k in stack] + [key]) if stack else key
        if val == "":
            stack.append((indent, key))
        else:
            items.append((path.lower(), val, lineno))
    return items


def is_non_loopback_cleartext(url: str) -> bool:
    low = url.lower()
    if not (low.startswith("http://") or low.startswith("ws://")):
        return False
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return True
    return bool(host) and host not in LOOPBACK_HOSTS


def audit_homepage(yaml_text: str = "", env_text: str = "") -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    env = parse_dotenv(env_text)
    kv_list = parse_simple_yaml(yaml_text)

    # HP-001: HOMEPAGE_ALLOWED_HOSTS wildcard or missing
    allowed_hosts = env.get("HOMEPAGE_ALLOWED_HOSTS", "")
    if env_text.strip() and not allowed_hosts:
        findings.append({
            "rule_id": "HP-001", "severity": "HIGH",
            "message": "HOMEPAGE_ALLOWED_HOSTS is unset in .env; restrict explicit Host headers to prevent Host-header poisoning.",
        })
    elif "*" in [h.strip() for h in allowed_hosts.split(",") if h.strip()]:
        findings.append({
            "rule_id": "HP-001", "severity": "CRITICAL",
            "message": "HOMEPAGE_ALLOWED_HOSTS contains wildcard '*'; bind to explicit domain(s) only.",
        })

    # HP-002: Debug logging enabled in .env or settings.yaml
    if env.get("LOG_LEVEL", "").lower() == "debug" or any(
        k.endswith("loglevel") and v.lower() == "debug" for k, v, _ in kv_list
    ):
        findings.append({
            "rule_id": "HP-002", "severity": "MEDIUM",
            "message": "Debug logging enabled; may expose API tokens, proxy headers, and internal service responses.",
        })

    # HP-003: Hardcoded plaintext secrets in YAML instead of {{HOMEPAGE_VAR_*}}
    secret_key_re = re.compile(r"(^|\.)(key|apikey|api_key|password|token|secret|access_token|client_secret|auth_token|private_key)$")
    for k, v, lineno in kv_list:
        if secret_key_re.search(k):
            if not re.match(r"^\{\{\s*HOMEPAGE_(VAR|FILE)_[A-Z0-9_]+\s*\}\}$", v):
                findings.append({
                    "rule_id": "HP-003", "severity": "CRITICAL",
                    "line": lineno,
                    "message": f"Plaintext credential at '{k}' (line {lineno}); use '{{{{HOMEPAGE_VAR_*}}}}' or '{{{{HOMEPAGE_FILE_*}}}}' indirection.",
                })

    # HP-004: Weak or placeholder HOMEPAGE_VAR_* secrets in .env
    for k, v in env.items():
        if k.startswith("HOMEPAGE_VAR_") and any(tok in k for tok in ("KEY", "PASS", "SECRET", "TOKEN")):
            if v.lower() in WEAK_SECRETS or len(v) < 12:
                findings.append({
                    "rule_id": "HP-004", "severity": "HIGH",
                    "message": f"Weak or short secret in {k} (<12 chars or placeholder value).",
                })

    # HP-005: Non-loopback plaintext HTTP/WS base/widget/bookmark URLs
    for k, v, lineno in kv_list:
        if k.endswith(("url", "href", "base", "endpoint")) and is_non_loopback_cleartext(v):
            findings.append({
                "rule_id": "HP-005", "severity": "HIGH",
                "line": lineno,
                "message": f"Unencrypted HTTP/WS URL on non-loopback host at '{k}' (line {lineno}): {v}",
            })

    # HP-006: Direct Docker socket path instead of read-only socket proxy
    for k, v, lineno in kv_list:
        if "docker.sock" in v.lower():
            findings.append({
                "rule_id": "HP-006", "severity": "HIGH",
                "line": lineno,
                "message": f"Direct Docker socket reference at '{k}' (line {lineno}); route through a restricted read-only docker-socket-proxy.",
            })

    # HP-007: Unauthenticated public bind on 0.0.0.0 / :: via HOSTNAME in .env
    if env.get("HOSTNAME", "").strip() in {"0.0.0.0", "::", "[::]"}:
        findings.append({
            "rule_id": "HP-007", "severity": "MEDIUM",
            "message": "HOSTNAME binds all interfaces (0.0.0.0/::); bind 127.0.0.1 behind an authenticating TLS reverse proxy.",
        })

    # HP-008: Unsafe NEXT_PUBLIC_* variable leaking secrets to browser bundle
    for k, v in env.items():
        if k.startswith("NEXT_PUBLIC_") and any(tok in k for tok in ("KEY", "SECRET", "TOKEN", "PASS")):
            findings.append({
                "rule_id": "HP-008", "severity": "CRITICAL",
                "message": f"{k} exposes a secret to the client-side Next.js bundle; use HOMEPAGE_VAR_* instead.",
            })

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}


def _self_test() -> None:
    vuln_yaml = """
title: Homelab
base: http://dash.corp.example.com
logLevel: debug
my-docker:
  socket: /var/run/docker.sock
services:
  - Sonarr:
      href: http://sonarr.internal.example.com:8989
      widget:
        type: sonarr
        url: ws://sonarr.internal.example.com:8989
        key: hardcoded_plaintext_api_key_123
        access_token: plain_token_abc
"""
    vuln_env = """
HOMEPAGE_ALLOWED_HOSTS=*
HOSTNAME=::
LOG_LEVEL=debug
HOMEPAGE_VAR_SONARR_KEY=changeme
NEXT_PUBLIC_API_SECRET=leaked_in_bundle
"""
    res_v = audit_homepage(vuln_yaml, vuln_env)
    rule_ids = {f["rule_id"] for f in res_v["findings"]}
    expected = {"HP-001", "HP-002", "HP-003", "HP-004", "HP-005", "HP-006", "HP-007", "HP-008"}
    assert expected.issubset(rule_ids), f"Missing rules: {expected - rule_ids}"
    assert res_v["score"] == 0, f"Expected score 0 on vulnerable config, got {res_v['score']}"
    assert strip_inline_comment('"abc\\" # not comment" # real') == '"abc\\" # not comment"'

    hardened_yaml = """
title: Homelab
base: https://dash.corp.example.com
logLevel: info
my-docker:
  host: docker-socket-proxy
  port: 2375
services:
  - Sonarr:
      href: https://sonarr.corp.example.com
      widget:
        type: sonarr
        url: http://127.0.0.1:8989
        key: "{{HOMEPAGE_VAR_SONARR_KEY}}"
"""
    hardened_env = """
HOMEPAGE_ALLOWED_HOSTS=dash.corp.example.com
HOSTNAME=127.0.0.1
LOG_LEVEL=warn
HOMEPAGE_VAR_SONARR_KEY=9f8e7d6c5b4a3210fedcba9876543210
"""
    res_h = audit_homepage(hardened_yaml, hardened_env)
    assert res_h["findings_count"] == 0, f"False positives on hardened config: {res_h['findings']}"
    assert res_h["score"] == 100
    print(f"HOMEPAGE AUDITOR SELF-TEST PASS: vuln_rules={len(rule_ids)}/8, hardened_fp=0")


if __name__ == "__main__":
    if len(sys.argv) == 1 or sys.argv[1] == "--self-test":
        _self_test()
    else:
        y_path = Path(sys.argv[1])
        e_path = Path(sys.argv[2]) if len(sys.argv) > 2 else None
        out = audit_homepage(
            y_path.read_text(encoding="utf-8"),
            e_path.read_text(encoding="utf-8") if e_path and e_path.exists() else "",
        )
        print(json.dumps(out, indent=2, ensure_ascii=False))
