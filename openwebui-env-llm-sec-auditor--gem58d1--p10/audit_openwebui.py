#!/usr/bin/env python3
"""Open WebUI .env / Container Environment Security Auditor."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}
WEAK_SECRETS = {"", "t0p-s3cr3t", "secret", "changeme", "openwebui", "password", "123456"}


def strip_inline_comment(val: str) -> str:
    val = val.strip()
    if not val:
        return ""
    if val[0] in ("'", '"'):
        q = val[0]
        out = []
        i = 1
        while i < len(val):
            ch = val[i]
            if ch == "\\" and q == '"' and i + 1 < len(val):
                out.append(val[i + 1])
                i += 2
                continue
            if ch == q:
                return "".join(out)
            out.append(ch)
            i += 1
        return "".join(out)
    m = re.search(r"(?:^|\s)#", val)
    if m:
        val = val[: m.start()]
    return val.strip()


def parse_env(text: str) -> Dict[str, Tuple[int, str]]:
    env: Dict[str, Tuple[int, str]] = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- "):
            line = line[2:].strip()
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip().strip('"').strip("'")
        if not re.match(r"^[A-Z][A-Z0-9_]*$", key):
            continue
        env[key] = (lineno, strip_inline_comment(v))
    return env


def is_true(val: str) -> bool:
    return val.strip().lower() in {"1", "true", "yes", "on"}


def is_false(val: str) -> bool:
    return val.strip().lower() in {"0", "false", "no", "off"}


def audit_config(text: str) -> List[Dict[str, object]]:
    env = parse_env(text)
    findings: List[Dict[str, object]] = []

    def add(rule_id: str, severity: str, key: str, line: int, message: str, remediation: str) -> None:
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "line": line,
            "message": message,
            "remediation": remediation,
        })

    if "WEBUI_AUTH" in env and is_false(env["WEBUI_AUTH"][1]):
        add(
            "OW-001", "CRITICAL", "WEBUI_AUTH", env["WEBUI_AUTH"][0],
            "WEBUI_AUTH=false disables authentication for all chats, RAG files, and API keys.",
            "Set WEBUI_AUTH=true in any shared or network-reachable deployment.",
        )

    if "WEBUI_SECRET_KEY" in env:
        ln, sk = env["WEBUI_SECRET_KEY"]
        if sk.lower() in WEAK_SECRETS or len(sk) < 32:
            add(
                "OW-002", "CRITICAL", "WEBUI_SECRET_KEY", ln,
                f"WEBUI_SECRET_KEY is default or too short (length={len(sk)}, require >= 32).",
                "Generate a 32+ byte random secret with `openssl rand -hex 32`.",
            )
    else:
        add(
            "OW-002", "HIGH", "WEBUI_SECRET_KEY", 0,
            "WEBUI_SECRET_KEY is not explicitly pinned; JWT sessions may use weak or ephemeral keys.",
            "Set WEBUI_SECRET_KEY to a persistent 32+ char random secret.",
        )

    signup_on = "ENABLE_SIGNUP" in env and is_true(env["ENABLE_SIGNUP"][1])
    default_role = env.get("DEFAULT_USER_ROLE", (0, "pending"))[1].lower()
    if signup_on and default_role == "admin":
        add(
            "OW-003", "CRITICAL", "DEFAULT_USER_ROLE", env.get("DEFAULT_USER_ROLE", env["ENABLE_SIGNUP"])[0],
            "ENABLE_SIGNUP=true combined with DEFAULT_USER_ROLE=admin grants every new user admin access.",
            "Set DEFAULT_USER_ROLE=pending (or disable ENABLE_SIGNUP=false).",
        )
    elif signup_on and default_role == "user":
        add(
            "OW-003", "MEDIUM", "ENABLE_SIGNUP", env["ENABLE_SIGNUP"][0],
            "Open self-registration (ENABLE_SIGNUP=true) auto-approves accounts as 'user'.",
            "Set DEFAULT_USER_ROLE=pending or ENABLE_SIGNUP=false.",
        )

    if "CORS_ALLOW_ORIGIN" in env:
        ln, cors = env["CORS_ALLOW_ORIGIN"]
        origins = [o.strip() for o in cors.split(";") if o.strip()]
        if "*" in origins:
            add(
                "OW-004", "HIGH", "CORS_ALLOW_ORIGIN", ln,
                "CORS_ALLOW_ORIGIN includes wildcard '*', weakening cross-origin isolation.",
                "Restrict CORS_ALLOW_ORIGIN to your explicit HTTPS origin(s).",
            )

    for url_key in ("OPENAI_API_BASE_URL", "OLLAMA_BASE_URL"):
        if url_key in env and env[url_key][1]:
            ln, raw_url = env[url_key]
            try:
                parsed = urlparse(raw_url)
            except ValueError:
                continue
            host = (parsed.hostname or "").lower()
            if parsed.scheme.lower() == "http" and host not in LOOPBACK_HOSTS:
                add(
                    "OW-005", "HIGH", url_key, ln,
                    f"{url_key} uses plaintext HTTP to non-loopback host '{host}', exposing prompts/API keys.",
                    f"Switch {url_key} to https:// for remote LLM endpoints.",
                )

    if "ENABLE_COMMUNITY_SHARING" in env and is_true(env["ENABLE_COMMUNITY_SHARING"][1]):
        add(
            "OW-006", "MEDIUM", "ENABLE_COMMUNITY_SHARING", env["ENABLE_COMMUNITY_SHARING"][0],
            "ENABLE_COMMUNITY_SHARING=true allows exporting prompts/models to external community servers.",
            "Set ENABLE_COMMUNITY_SHARING=false for private or enterprise workspaces.",
        )

    if "ENABLE_CODE_EXECUTION" in env and is_true(env["ENABLE_CODE_EXECUTION"][1]):
        engine = env.get("CODE_EXECUTION_ENGINE", (0, "pyodide"))[1].lower()
        if engine != "pyodide":
            add(
                "OW-007", "HIGH", "CODE_EXECUTION_ENGINE", env["ENABLE_CODE_EXECUTION"][0],
                f"Server-side code execution enabled with engine='{engine}'.",
                "Use client-side 'pyodide' or isolate Jupyter in a locked-down sandbox container.",
            )

    return findings


def run_self_test() -> None:
    insecure_env = """
    export WEBUI_AUTH=false
    WEBUI_SECRET_KEY="t0p-s3cr3t"
    ENABLE_SIGNUP=true
    DEFAULT_USER_ROLE=admin
    CORS_ALLOW_ORIGIN="*"
    OPENAI_API_BASE_URL="http://llm-gateway.example.com/v1"
    ENABLE_COMMUNITY_SHARING=true
    ENABLE_CODE_EXECUTION=true
    CODE_EXECUTION_ENGINE=jupyter
    """
    bad = audit_config(insecure_env)
    bad_ids = {f["rule_id"] for f in bad}
    expected = {"OW-001", "OW-002", "OW-003", "OW-004", "OW-005", "OW-006", "OW-007"}
    assert expected.issubset(bad_ids), f"Missing rules: {expected - bad_ids}"

    secure_env = """
    export WEBUI_AUTH=true
    WEBUI_SECRET_KEY="a7f9c2e4b1d8036f5a9e2c4b7d108f3a9c5e7b2d4f6a8c0e" # 48 hex chars
    ENABLE_SIGNUP=false
    DEFAULT_USER_ROLE=pending
    CORS_ALLOW_ORIGIN="https://chat.example.com"
    OPENAI_API_BASE_URL="https://api.openai.com/v1"
    OLLAMA_BASE_URL="http://127.0.0.1:11434"
    ENABLE_COMMUNITY_SHARING=false
    ENABLE_CODE_EXECUTION=true
    CODE_EXECUTION_ENGINE=pyodide
    """
    good = audit_config(secure_env)
    assert good == [], f"Expected 0 findings on secure Open WebUI env, got: {good}"
    print(f"OPENWEBUI SELF-TEST PASS: insecure_findings={len(bad)}, secure_findings=0")


def main() -> int:
    parser = argparse.ArgumentParser(description="Open WebUI .env Security Auditor")
    parser.add_argument("file", nargs="?", help="Path to Open WebUI .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.file:
        parser.error("Provide a file path or --self-test")
    text = Path(args.file).read_text(encoding="utf-8")
    findings = audit_config(text)
    if args.json:
        print(json.dumps({"file": args.file, "count": len(findings), "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}) {f['key']}: {f['message']}")
        if not findings:
            print("PASS: 0 security findings.")
    return 1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
