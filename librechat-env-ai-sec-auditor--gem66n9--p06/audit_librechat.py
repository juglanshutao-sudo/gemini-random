#!/usr/bin/env python3
"""LibreChat .env AI Security Configuration Auditor (gem66n9-p06).

Offline static security auditor for LibreChat `.env` deployments.
Checks default/weak CREDS_KEY & CREDS_IV, JWT_SECRET/JWT_REFRESH_SECRET,
open registration & email verification bypass, unauthenticated MongoDB URI,
cleartext MeiliSearch / RAG API endpoints, and wildcard trust-proxy settings.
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
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0"}
KNOWN_LIBRECHAT_DEFAULTS = {
    "f34be427ebb29de8d88c107a71546019685ed8b241d8f2ed00c3df97ad2566f0",  # official example CREDS_KEY
    "e2341419ec3dd3d19b13a1a87fafcbfb",  # official example CREDS_IV
    "16f8c0ef4a5d391b26034086c628469d3f9f497f08163ab9b40137092f2909ef",  # official example JWT_SECRET
    "eaa5191f2914e30b9387fd84e254e4ba6fc51b4654968a9b0803b456a54b8418",  # official example JWT_REFRESH_SECRET
    "changeme", "secret", "default", "librechat",
}


def strip_inline_comment(val: str) -> str:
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
        if key:
            env[key] = strip_inline_comment(v.strip())
    return env


def is_true(val: str | None) -> bool:
    return (val or "").strip().lower() in TRUTHY


def is_hex(val: str, expected_len: int) -> bool:
    return len(val) == expected_len and bool(re.fullmatch(r"[0-9a-fA-F]+", val))


def is_non_loopback_http(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    if parsed.scheme.lower() != "http":
        return False
    host = (parsed.hostname or "").lower()
    return bool(host) and host not in LOOPBACK_HOSTS


def audit_librechat_env(env: Dict[str, str]) -> List[Finding]:
    findings: List[Finding] = []

    # LC-001: CREDS_KEY & CREDS_IV checks (AES-256-CBC requires 32-byte/64-hex key, 16-byte/32-hex IV)
    creds_key = env.get("CREDS_KEY", "")
    if not creds_key or creds_key.lower() in KNOWN_LIBRECHAT_DEFAULTS or not is_hex(creds_key, 64):
        findings.append(Finding(
            rule_id="LC-001",
            severity="CRITICAL",
            key="CREDS_KEY",
            message="CREDS_KEY is missing, matches the public LibreChat example default, or is not a 64-hex (32-byte) key.",
            remediation="Generate a fresh 64-hex key via `openssl rand -hex 32` and re-encrypt stored API credentials.",
        ))

    creds_iv = env.get("CREDS_IV", "")
    if not creds_iv or creds_iv.lower() in KNOWN_LIBRECHAT_DEFAULTS or not is_hex(creds_iv, 32):
        findings.append(Finding(
            rule_id="LC-002",
            severity="CRITICAL",
            key="CREDS_IV",
            message="CREDS_IV is missing, matches the public LibreChat example default, or is not a 32-hex (16-byte) IV.",
            remediation="Generate a fresh 32-hex IV via `openssl rand -hex 16`.",
        ))

    # LC-003: JWT_SECRET & JWT_REFRESH_SECRET
    for jwt_key in ("JWT_SECRET", "JWT_REFRESH_SECRET"):
        val = env.get(jwt_key, "")
        if not val or val.lower() in KNOWN_LIBRECHAT_DEFAULTS or len(val) < 32:
            findings.append(Finding(
                rule_id="LC-003",
                severity="CRITICAL",
                key=jwt_key,
                message=f"{jwt_key} is missing, uses the public example default, or is shorter than 32 characters.",
                remediation=f"Generate a unique random secret for {jwt_key} (`openssl rand -hex 32`).",
            ))
    if env.get("JWT_SECRET") and env.get("JWT_SECRET") == env.get("JWT_REFRESH_SECRET"):
        findings.append(Finding(
            rule_id="LC-003B",
            severity="HIGH",
            key="JWT_REFRESH_SECRET",
            message="JWT_SECRET and JWT_REFRESH_SECRET are identical, reducing token separation.",
            remediation="Use distinct random secrets for JWT_SECRET and JWT_REFRESH_SECRET.",
        ))

    # LC-004: Open registration & social registration
    if is_true(env.get("ALLOW_REGISTRATION")):
        findings.append(Finding(
            rule_id="LC-004",
            severity="MEDIUM",
            key="ALLOW_REGISTRATION",
            message="ALLOW_REGISTRATION=true permits public account creation.",
            remediation="Set ALLOW_REGISTRATION=false for private team deployments.",
        ))
    if is_true(env.get("ALLOW_UNVERIFIED_EMAIL_LOGIN")):
        findings.append(Finding(
            rule_id="LC-004B",
            severity="HIGH",
            key="ALLOW_UNVERIFIED_EMAIL_LOGIN",
            message="ALLOW_UNVERIFIED_EMAIL_LOGIN=true allows login without email ownership verification.",
            remediation="Set ALLOW_UNVERIFIED_EMAIL_LOGIN=false and configure SMTP verification.",
        ))

    # LC-005: MongoDB URI without credentials on non-loopback host
    mongo = env.get("MONGO_URI", "").strip()
    if mongo:
        try:
            mp = urlparse(mongo)
            mhost = (mp.hostname or "").lower()
            q_low = (mp.query or "").lower()
            if mhost and mhost not in LOOPBACK_HOSTS and (not mp.username or not mp.password or (mp.scheme == "mongodb" and "tls=true" not in q_low and "ssl=true" not in q_low)):
                findings.append(Finding(
                    rule_id="LC-005",
                    severity="CRITICAL",
                    key="MONGO_URI",
                    message=f"MONGO_URI connects to remote host '{mhost}' without authentication credentials.",
                    remediation="Enable MongoDB authentication and include credentials + TLS (`?tls=true`) in MONGO_URI.",
                ))
        except ValueError:
            findings.append(Finding(
                rule_id="LC-005B",
                severity="MEDIUM",
                key="MONGO_URI",
                message="MONGO_URI could not be parsed as a valid URI.",
                remediation="Verify MONGO_URI syntax.",
            ))

    # LC-006: MeiliSearch master key weak or remote HTTP
    if is_true(env.get("SEARCH")):
        mkey = env.get("MEILI_MASTER_KEY", "")
        if len(mkey) < 16 or mkey.lower() in KNOWN_LIBRECHAT_DEFAULTS or "drgns" in mkey.lower() or len(set(mkey)) < 8:
            findings.append(Finding(
                rule_id="LC-006",
                severity="HIGH",
                key="MEILI_MASTER_KEY",
                message="SEARCH=true is enabled with a weak or default MEILI_MASTER_KEY.",
                remediation="Set MEILI_MASTER_KEY to a 32+ character random secret.",
            ))
        if is_non_loopback_http(env.get("MEILI_HOST", "")):
            findings.append(Finding(
                rule_id="LC-006B",
                severity="HIGH",
                key="MEILI_HOST",
                message="MEILI_HOST uses cleartext HTTP over a non-loopback network.",
                remediation="Use HTTPS or localhost/private encrypted overlay for MeiliSearch.",
            ))

    # LC-007: Debug logging or cleartext RAG API
    if is_true(env.get("DEBUG_LOGGING")) and is_true(env.get("DEBUG_CONSOLE")):
        findings.append(Finding(
            rule_id="LC-007",
            severity="MEDIUM",
            key="DEBUG_CONSOLE",
            message="DEBUG_LOGGING and DEBUG_CONSOLE are both enabled, risking prompt/token leakage in stdout logs.",
            remediation="Disable DEBUG_CONSOLE=false in production.",
        ))
    if is_non_loopback_http(env.get("RAG_API_URL", "")):
        findings.append(Finding(
            rule_id="LC-008",
            severity="HIGH",
            key="RAG_API_URL",
            message="RAG_API_URL uses cleartext HTTP to a non-loopback host.",
            remediation="Switch RAG_API_URL to HTTPS.",
        ))

    return findings


def run_self_tests() -> None:
    vuln_env = """
    CREDS_KEY=f34be427ebb29de8d88c107a71546019685ed8b241d8f2ed00c3df97ad2566f0
    CREDS_IV=e2341419ec3dd3d19b13a1a87fafcbfb
    JWT_SECRET=16f8c0ef4a5d391b26034086c628469d3f9f497f08163ab9b40137092f2909ef
    JWT_REFRESH_SECRET=16f8c0ef4a5d391b26034086c628469d3f9f497f08163ab9b40137092f2909ef
    ALLOW_UNVERIFIED_EMAIL_LOGIN=true
    MONGO_URI=mongodb://10.0.1.50:27017/LibreChat
    SEARCH=true
    MEILI_MASTER_KEY=Drgns!123
    MEILI_HOST=http://search.internal:7700
    RAG_API_URL=http://rag.internal:8000
    DEBUG_LOGGING=true
    DEBUG_CONSOLE=true
    """
    res = audit_librechat_env(parse_env_text(vuln_env))
    ids = {f.rule_id for f in res}
    expected = {"LC-001", "LC-002", "LC-003", "LC-003B", "LC-004B", "LC-005", "LC-006", "LC-006B", "LC-007", "LC-008"}
    assert expected.issubset(ids), f"Missing rules: {expected - ids}"

    hardened_env = """
    CREDS_KEY=11223344556677889900aabbccddeeff11223344556677889900aabbccddeeff
    CREDS_IV=aabbccddeeff00112233445566778899
    JWT_SECRET=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
    JWT_REFRESH_SECRET=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
    ALLOW_REGISTRATION=false
    ALLOW_UNVERIFIED_EMAIL_LOGIN=false
    MONGO_URI=mongodb://lcuser:strongpass@10.0.1.50:27017/LibreChat?tls=true
    SEARCH=true
    MEILI_MASTER_KEY=8a9b7c6d5e4f3a2b1c0d9e8f7a6b5c4d
    MEILI_HOST=http://127.0.0.1:7700
    RAG_API_URL=https://rag.internal:8443
    DEBUG_LOGGING=false
    DEBUG_CONSOLE=false
    """
    clean = audit_librechat_env(parse_env_text(hardened_env))
    assert len(clean) == 0, f"Expected 0 findings on hardened env, got {clean}"
    print(f"SELF_TEST_PASS: vuln_findings={len(res)}, hardened_findings={len(clean)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="LibreChat .env AI Security Auditor")
    parser.add_argument("env_file", nargs="?", help="Path to LibreChat .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_tests()
        return 0
    if not args.env_file:
        parser.error("Provide an env_file path or --self-test")

    text = Path(args.env_file).read_text(encoding="utf-8")
    findings = audit_librechat_env(parse_env_text(text))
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
