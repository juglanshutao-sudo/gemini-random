#!/usr/bin/env python3
"""ChromaDB .env & Server Config Security Auditor (P07 / gem98v4).

Audits ChromaDB vector database environment files (`.env` / container env) for
production hardening and data-leakage risks:
  - CHR-001: Public non-loopback `CHROMA_SERVER_HOST` (`0.0.0.0` / `::`) with no auth provider
  - CHR-002: Missing `CHROMA_SERVER_AUTHN_CREDENTIALS` or weak/placeholder token/password
  - CHR-003: `ALLOW_RESET=TRUE` enabled in production (allows unguarded full database wipe)
  - CHR-004: Wildcard CORS `CHROMA_SERVER_CORS_ALLOW_ORIGINS` containing `*`
  - CHR-005: Telemetry enabled (`ANONYMIZED_TELEMETRY=TRUE` or unset) in air-gapped/enterprise deployments
  - CHR-006: Plaintext `CHROMA_SERVER_SSL_ENABLED=FALSE` on non-loopback host
  - CHR-007: Non-persistent in-memory mode (`IS_PERSISTENT=FALSE`) risking silent vector loss
  - CHR-008: Embedded plaintext OpenAI / Cohere / HuggingFace API keys with weak or leaked patterns
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "test", "default",
    "chroma", "chromadb", "test-token", "123456", "12345678", "replace_me",
}
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
SEVERITY_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def _strip_comment(line: str) -> str:
    in_s = False
    in_d = False
    escaped = False
    for i, ch in enumerate(line):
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
        elif ch == "#" and not in_s and not in_d:
            return line[:i]
    return line


def parse_env(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in text.splitlines():
        line = _strip_comment(raw).strip()
        if not line:
            continue
        m = re.match(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if not m:
            continue
        k, v = m.group(1).upper(), m.group(2).strip()
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            v = v[1:-1]
        env[k] = v
    return env


def _is_true(val: str | None, default: bool = False) -> bool:
    if val is None or val == "":
        return default
    return val.strip().lower() in ("true", "1", "yes", "on")


def _is_weak_cred(val: str) -> bool:
    s = val.strip()
    # Basic auth format user:pass
    if ":" in s:
        _, pwd = s.split(":", 1)
        s = pwd.strip()
    if len(s) < 16 or s.lower() in WEAK_SECRETS or len(set(s)) < 5:
        return True
    return False


def audit_chromadb_env(text: str) -> list[Finding]:
    env = parse_env(text)
    findings: list[Finding] = []

    host = env.get("CHROMA_SERVER_HOST", "0.0.0.0").strip().lower()
    is_public = host.strip("[]") not in LOOPBACK_HOSTS

    authn_provider = env.get("CHROMA_SERVER_AUTHN_PROVIDER", "").strip()
    authn_creds = env.get("CHROMA_SERVER_AUTHN_CREDENTIALS", "").strip()
    authn_creds_file = env.get("CHROMA_SERVER_AUTHN_CREDENTIALS_FILE", "").strip()

    # CHR-001: Public host without auth provider
    if is_public and not authn_provider:
        findings.append(Finding(
            rule_id="CHR-001",
            severity="CRITICAL",
            key="CHROMA_SERVER_AUTHN_PROVIDER",
            message=f"ChromaDB listens on non-loopback host `{host}` without `CHROMA_SERVER_AUTHN_PROVIDER`.",
            remediation="Enable token or basic auth provider (e.g. `chromadb.auth.token_authn.TokenAuthenticationServerProvider`) or bind to `127.0.0.1`.",
        ))

    # CHR-002: Missing or weak credentials when auth provider is set (or inline weak creds)
    if authn_provider and not authn_creds and not authn_creds_file:
        findings.append(Finding(
            rule_id="CHR-002",
            severity="CRITICAL",
            key="CHROMA_SERVER_AUTHN_CREDENTIALS",
            message="Auth provider is configured but neither `CHROMA_SERVER_AUTHN_CREDENTIALS` nor `..._FILE` is set.",
            remediation="Mount a secret file and set `CHROMA_SERVER_AUTHN_CREDENTIALS_FILE`.",
        ))
    elif authn_creds and _is_weak_cred(authn_creds):
        findings.append(Finding(
            rule_id="CHR-002",
            severity="CRITICAL",
            key="CHROMA_SERVER_AUTHN_CREDENTIALS",
            message="Weak or placeholder authentication credential configured in `CHROMA_SERVER_AUTHN_CREDENTIALS`.",
            remediation="Use a >=32-char random token loaded via `CHROMA_SERVER_AUTHN_CREDENTIALS_FILE`.",
        ))

    # CHR-003: ALLOW_RESET enabled
    if _is_true(env.get("ALLOW_RESET"), default=False):
        findings.append(Finding(
            rule_id="CHR-003",
            severity="HIGH",
            key="ALLOW_RESET",
            message="`ALLOW_RESET=TRUE` permits complete destructive reset of all collections via API.",
            remediation="Set `ALLOW_RESET=FALSE` in production environments.",
        ))

    # CHR-004: Wildcard CORS
    cors_raw = env.get("CHROMA_SERVER_CORS_ALLOW_ORIGINS", "").strip()
    if cors_raw:
        origins: list[str] = []
        if cors_raw.startswith("["):
            try:
                parsed = json.loads(cors_raw)
                if isinstance(parsed, list):
                    origins = [str(x).strip() for x in parsed]
            except json.JSONDecodeError:
                origins = [x.strip(" []\"'") for x in cors_raw.split(",")]
        else:
            origins = [x.strip().strip('"').strip("'") for x in cors_raw.split(",")]
        if any(o == "*" for o in origins):
            findings.append(Finding(
                rule_id="CHR-004",
                severity="HIGH",
                key="CHROMA_SERVER_CORS_ALLOW_ORIGINS",
                message="Wildcard `*` in `CHROMA_SERVER_CORS_ALLOW_ORIGINS` allows cross-origin vector queries from any site.",
                remediation="Restrict `CHROMA_SERVER_CORS_ALLOW_ORIGINS` to explicit trusted origins (JSON array).",
            ))

    # CHR-005: Telemetry enabled
    if _is_true(env.get("ANONYMIZED_TELEMETRY"), default=True):
        findings.append(Finding(
            rule_id="CHR-005",
            severity="LOW",
            key="ANONYMIZED_TELEMETRY",
            message="`ANONYMIZED_TELEMETRY` is enabled or unset (defaults to True), sending usage pings externally.",
            remediation="Set `ANONYMIZED_TELEMETRY=FALSE` for privacy-sensitive or air-gapped deployments.",
        ))

    # CHR-006: Plaintext HTTP on non-loopback
    ssl_enabled = _is_true(env.get("CHROMA_SERVER_SSL_ENABLED"), default=False)
    if is_public and not ssl_enabled:
        findings.append(Finding(
            rule_id="CHR-006",
            severity="HIGH",
            key="CHROMA_SERVER_SSL_ENABLED",
            message=f"ChromaDB listens on `{host}` without TLS (`CHROMA_SERVER_SSL_ENABLED` is false/unset).",
            remediation="Enable TLS termination or bind `CHROMA_SERVER_HOST=127.0.0.1` behind an HTTPS reverse proxy.",
        ))

    # CHR-007: Non-persistent mode
    if "IS_PERSISTENT" in env and not _is_true(env.get("IS_PERSISTENT"), default=True):
        findings.append(Finding(
            rule_id="CHR-007",
            severity="MEDIUM",
            key="IS_PERSISTENT",
            message="`IS_PERSISTENT=FALSE` stores embeddings in ephemeral memory only.",
            remediation="Set `IS_PERSISTENT=TRUE` and configure a backed `PERSIST_DIRECTORY` volume.",
        ))

    # CHR-008: Plaintext third-party embedding API keys in .env
    for api_key_name in ("OPENAI_API_KEY", "COHERE_API_KEY", "HUGGINGFACE_API_KEY", "GOOGLE_API_KEY"):
        if api_key_name in env and env[api_key_name].strip():
            findings.append(Finding(
                rule_id="CHR-008",
                severity="MEDIUM",
                key=api_key_name,
                message=f"Plaintext embedding provider key `{api_key_name}` found directly in `.env`.",
                remediation="Inject provider API keys via runtime secret mounts rather than static `.env` files.",
            ))

    return findings


def compute_score(findings: list[Finding]) -> int:
    return max(0, 100 - sum(SEVERITY_WEIGHT.get(f.severity, 5) for f in findings))


def run_self_test() -> None:
    bad_env = """
# Insecure ChromaDB .env
export CHROMA_SERVER_HOST=0.0.0.0
CHROMA_SERVER_AUTHN_CREDENTIALS="test-token"
ALLOW_RESET=true
CHROMA_SERVER_CORS_ALLOW_ORIGINS='["*"]'
IS_PERSISTENT=false
OPENAI_API_KEY="sk-live-example-1234567890"
"""
    good_env = """
CHROMA_SERVER_HOST=127.0.0.1
CHROMA_SERVER_AUTHN_PROVIDER=chromadb.auth.token_authn.TokenAuthenticationServerProvider
CHROMA_SERVER_AUTHN_CREDENTIALS_FILE=/run/secrets/chroma_token
ALLOW_RESET=FALSE
CHROMA_SERVER_CORS_ALLOW_ORIGINS='["https://search.internal.example"]'
ANONYMIZED_TELEMETRY=FALSE
CHROMA_SERVER_SSL_ENABLED=TRUE
IS_PERSISTENT=TRUE
PERSIST_DIRECTORY=/var/lib/chroma
"""
    f_bad = audit_chromadb_env(bad_env)
    bad_rules = {f.rule_id for f in f_bad}
    expected = {"CHR-001", "CHR-002", "CHR-003", "CHR-004", "CHR-005", "CHR-006", "CHR-007", "CHR-008"}
    assert expected.issubset(bad_rules), f"Missing rules: {expected - bad_rules}"

    f_good = audit_chromadb_env(good_env)
    assert len(f_good) == 0, f"Unexpected findings on hardened config: {f_good}"
    print(f"SELF-TEST PASS: bad_findings={len(f_bad)} (rules={sorted(bad_rules)}, score={compute_score(f_bad)}), good_findings=0 (score=100)")


def main() -> int:
    parser = argparse.ArgumentParser(description="ChromaDB .env Security Auditor")
    parser.add_argument("file", nargs="?", type=Path, help="Path to .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.file:
        parser.error("Provide a .env file path or --self-test")

    findings = audit_chromadb_env(args.file.read_text(encoding="utf-8"))
    score = compute_score(findings)
    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"ChromaDB Security Audit Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
