#!/usr/bin/env python3
"""Grist (.env) Self-Hosted Relational Spreadsheet Security Auditor.

Audits Grist environment configurations for unsandboxed Python formula
execution, weak session secrets, plaintext APP_HOME_URL, anonymous/unforced
login exposure, forward-auth header spoofing risks, and remote DB/Redis TLS.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import urlparse

WEAK_SECRETS = {
    "",
    "changeme",
    "secret",
    "grist",
    "password",
    "test",
    "default",
    "123456",
    "12345678",
    "not-a-secret",
    "dev-secret",
}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "db", "postgres", "redis"}
TRUTHY = {"1", "true", "yes", "on"}
FALSY = {"0", "false", "no", "off"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str
    line: int = 0


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: Dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def parse_env_value(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] in ('"', "'"):
        quote = raw[0]
        out: List[str] = []
        i = 1
        while i < len(raw):
            ch = raw[i]
            if quote == '"' and ch == "\\" and i + 1 < len(raw):
                nxt = raw[i + 1]
                out.append({"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}.get(nxt, nxt))
                i += 2
                continue
            if ch == quote:
                break
            out.append(ch)
            i += 1
        return "".join(out)
    m = re.search(r"\s+#", raw)
    if m:
        raw = raw[: m.start()]
    return raw.strip()


def parse_env_text(text: str) -> Dict[str, Tuple[str, int]]:
    env: Dict[str, Tuple[str, int]] = {}
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", k):
            continue
        env[k] = (parse_env_value(v), lineno)
    return env


def is_remote_host(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    if not h or h in LOCAL_HOSTS or h.startswith("127.") or h.endswith(".local"):
        return False
    return True


def safe_urlparse(url: str):
    try:
        p = urlparse(url)
        _ = p.port
        return p
    except ValueError:
        return None


def is_typeorm_ssl_secure(raw: str) -> bool:
    s = (raw or "").strip()
    if not s:
        return False
    sl = s.lower()
    if sl in TRUTHY or sl == "require":
        return True
    if s.startswith("{"):
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                ru = obj.get("rejectUnauthorized", True)
                if ru is False or (isinstance(ru, str) and ru.strip().lower() in {"false", "0", "no"}):
                    return False
                return True
        except Exception:
            return False
    return False


def audit_env(env: Dict[str, Tuple[str, int]]) -> List[Finding]:
    findings: List[Finding] = []

    def get(k: str) -> Tuple[str, int]:
        return env.get(k, ("", 0))

    # 1. Python formula sandbox flavor
    sandbox, ln = get("GRIST_SANDBOX_FLAVOR")
    if sandbox.lower() in {"", "unsandboxed"}:
        findings.append(
            Finding(
                rule_id="GRIST-001",
                severity="CRITICAL",
                key="GRIST_SANDBOX_FLAVOR",
                message=f"GRIST_SANDBOX_FLAVOR is '{sandbox or '<unset>'}'; user-authored Python formulas execute without sandbox isolation.",
                remediation="Set GRIST_SANDBOX_FLAVOR=gvisor (or pynbox/macSandboxExec) for isolated formula execution.",
                line=ln,
            )
        )

    # 2. Session secret strength
    sess, ln = get("GRIST_SESSION_SECRET")
    if not sess or sess.lower() in WEAK_SECRETS or len(sess) < 32 or shannon_entropy(sess) < 3.4:
        findings.append(
            Finding(
                rule_id="GRIST-002",
                severity="CRITICAL",
                key="GRIST_SESSION_SECRET",
                message="GRIST_SESSION_SECRET is missing, weak, or shorter than 32 characters.",
                remediation="Generate a strong >=32-byte random secret (`openssl rand -hex 32`) for cookie signing.",
                line=ln,
            )
        )

    # 3. APP_HOME_URL HTTPS enforcement
    home_url, ln = get("APP_HOME_URL")
    if home_url:
        parsed = safe_urlparse(home_url)
        if parsed is None or not parsed.scheme:
            findings.append(
                Finding(
                    rule_id="GRIST-003",
                    severity="MEDIUM",
                    key="APP_HOME_URL",
                    message=f"APP_HOME_URL ('{home_url}') is malformed.",
                    remediation="Set APP_HOME_URL to a valid https:// origin.",
                    line=ln,
                )
            )
        elif parsed.scheme.lower() == "http" and is_remote_host(parsed.hostname or ""):
            findings.append(
                Finding(
                    rule_id="GRIST-003",
                    severity="HIGH",
                    key="APP_HOME_URL",
                    message=f"APP_HOME_URL ('{home_url}') uses plaintext HTTP on a non-localhost host.",
                    remediation="Serve Grist over HTTPS and set APP_HOME_URL=https://...",
                    line=ln,
                )
            )

    # 4. Login / Anonymous exposure
    force_login, ln_fl = get("GRIST_FORCE_LOGIN")
    if force_login.lower() in FALSY:
        findings.append(
            Finding(
                rule_id="GRIST-004",
                severity="HIGH",
                key="GRIST_FORCE_LOGIN",
                message="GRIST_FORCE_LOGIN=false allows anonymous browsing of public or misconfigured workspaces.",
                remediation="Set GRIST_FORCE_LOGIN=true for private/team instances.",
                line=ln_fl,
            )
        )
    anon_pg, ln_ap = get("GRIST_ANON_PLAYGROUND")
    if anon_pg.lower() in TRUTHY:
        findings.append(
            Finding(
                rule_id="GRIST-005",
                severity="MEDIUM",
                key="GRIST_ANON_PLAYGROUND",
                message="GRIST_ANON_PLAYGROUND=true allows unauthenticated users to create and execute documents.",
                remediation="Set GRIST_ANON_PLAYGROUND=false unless running a public demo.",
                line=ln_ap,
            )
        )

    # 5. Forward Auth spoofing protection
    fa_hdr, ln_fa = get("GRIST_FORWARD_AUTH_HEADER")
    if fa_hdr:
        trust_proxy, _ = get("GRIST_FORWARD_AUTH_TRUSTED_PROXIES")
        fa_login, _ = get("GRIST_FORWARD_AUTH_LOGIN_PATH")
        if not fa_login:
            findings.append(
                Finding(
                    rule_id="GRIST-006",
                    severity="MEDIUM",
                    key="GRIST_FORWARD_AUTH_LOGIN_PATH",
                    message="GRIST_FORWARD_AUTH_HEADER is enabled without GRIST_FORWARD_AUTH_LOGIN_PATH.",
                    remediation="Configure GRIST_FORWARD_AUTH_LOGIN_PATH and ensure only the auth proxy can reach Grist.",
                    line=ln_fa,
                )
            )
        if not trust_proxy:
            findings.append(
                Finding(
                    rule_id="GRIST-007",
                    severity="HIGH",
                    key="GRIST_FORWARD_AUTH_HEADER",
                    message="GRIST_FORWARD_AUTH_HEADER is set without GRIST_FORWARD_AUTH_TRUSTED_PROXIES; direct requests could spoof user identity headers.",
                    remediation="Restrict network access to the reverse proxy and set GRIST_FORWARD_AUTH_TRUSTED_PROXIES.",
                    line=ln_fa,
                )
            )

    # 6. TypeORM / PostgreSQL database settings
    db_type, _ = get("TYPEORM_TYPE")
    db_host, ln_dbh = get("TYPEORM_HOST")
    db_pass, ln_dbp = get("TYPEORM_PASSWORD")
    db_ssl, _ = get("TYPEORM_SSL")
    if db_type.lower() in {"postgres", "mysql", "mariadb"}:
        if not db_pass or db_pass.lower() in WEAK_SECRETS or len(db_pass) < 14:
            findings.append(
                Finding(
                    rule_id="GRIST-008",
                    severity="CRITICAL",
                    key="TYPEORM_PASSWORD",
                    message="TYPEORM_PASSWORD is missing or weak.",
                    remediation="Use a strong >=16-char random password injected via secrets.",
                    line=ln_dbp,
                )
            )
        if is_remote_host(db_host) and not is_typeorm_ssl_secure(db_ssl):
            findings.append(
                Finding(
                    rule_id="GRIST-009",
                    severity="HIGH",
                    key="TYPEORM_HOST",
                    message=f"Remote database '{db_host}' does not enforce TLS (TYPEORM_SSL unset/false).",
                    remediation="Enable TYPEORM_SSL=true (or JSON SSL config) for remote database connections.",
                    line=ln_dbh,
                )
            )

    # 7. Redis URL
    redis_url, ln_red = get("REDIS_URL")
    if redis_url:
        parsed = safe_urlparse(redis_url)
        if parsed is None:
            findings.append(
                Finding(
                    rule_id="GRIST-010",
                    severity="MEDIUM",
                    key="REDIS_URL",
                    message=f"Malformed REDIS_URL '{redis_url}'.",
                    remediation="Use a valid rediss://:password@host:6379 URI.",
                    line=ln_red,
                )
            )
        else:
            if is_remote_host(parsed.hostname or "") and (parsed.scheme or "").lower() != "rediss":
                findings.append(
                    Finding(
                        rule_id="GRIST-010",
                        severity="HIGH",
                        key="REDIS_URL",
                        message=f"Remote Redis '{parsed.hostname}' uses unencrypted scheme '{parsed.scheme}'.",
                        remediation="Use rediss:// with TLS enabled for remote Redis.",
                        line=ln_red,
                    )
                )
            if not parsed.password:
                findings.append(
                    Finding(
                        rule_id="GRIST-011",
                        severity="MEDIUM",
                        key="REDIS_URL",
                        message="REDIS_URL has no authentication password.",
                        remediation="Enable Redis authentication and supply credentials via secret-managed REDIS_URL.",
                        line=ln_red,
                    )
                )

    return findings


def compute_score(findings: List[Finding]) -> int:
    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 10, "LOW": 4}
    return max(0, 100 - sum(weights.get(f.severity, 5) for f in findings))


def run_self_test() -> int:
    secure_cfg = """
    GRIST_SANDBOX_FLAVOR=gvisor
    GRIST_SESSION_SECRET="4d9f1a7c8b2e6d3f5a0c9e8b7d6a5f4e3c2b1a0987654321fedcba9876543210"
    APP_HOME_URL="https://grist.example.org"
    GRIST_FORCE_LOGIN=true
    GRIST_ANON_PLAYGROUND=false
    GRIST_FORWARD_AUTH_HEADER="X-Forwarded-User"
    GRIST_FORWARD_AUTH_LOGIN_PATH="/auth/login"
    GRIST_FORWARD_AUTH_TRUSTED_PROXIES="10.0.0.1/32"
    TYPEORM_TYPE=postgres
    TYPEORM_HOST=db.example.org
    TYPEORM_PASSWORD="P9#vL3!mQ7@xR2$nK5^wT8"
    TYPEORM_SSL=true
    REDIS_URL="rediss://:R3d1sP@ssW0rd!@redis.example.org:6379"
    """
    f_sec = audit_env(parse_env_text(secure_cfg))
    assert len(f_sec) == 0, f"Expected 0 findings on hardened config, got {f_sec}"

    vuln_cfg = """
    export GRIST_SANDBOX_FLAVOR=unsandboxed # dangerous
    GRIST_SESSION_SECRET=changeme
    APP_HOME_URL=http://grist.example.org
    GRIST_FORCE_LOGIN=false
    GRIST_ANON_PLAYGROUND=true
    GRIST_FORWARD_AUTH_HEADER="X-Forwarded-User"
    TYPEORM_TYPE=postgres
    TYPEORM_HOST=10.10.10.5
    TYPEORM_PASSWORD=grist
    REDIS_URL="redis://10.10.10.6:6379"
    """
    f_vuln = audit_env(parse_env_text(vuln_cfg))
    ids = {f.rule_id for f in f_vuln}
    expected = {f"GRIST-{i:03d}" for i in range(1, 12)}
    assert expected.issubset(ids), f"Missing expected findings: {expected - ids}"

    print(
        f"SELF-TEST PASS: secure=0 findings (score=100), vulnerable={len(f_vuln)} findings (score={compute_score(f_vuln)})"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Grist .env configuration for security misconfigurations.")
    parser.add_argument("env_file", nargs="?", help="Path to Grist .env file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.env_file:
        parser.error("Provide an env_file path or use --self-test.")

    text = Path(args.env_file).read_text(encoding="utf-8")
    findings = audit_env(parse_env_text(text))
    score = compute_score(findings)
    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=False))
    else:
        print(f"Grist Security Audit Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            loc = f" (line {f.line})" if f.line else ""
            print(f"[{f.severity}] {f.rule_id} {f.key}{loc}: {f.message}\n  -> Fix: {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
