#!/usr/bin/env python3
"""Offline security configuration auditor for RomM retro game library (.env)."""
from __future__ import annotations
import argparse
import ipaddress
import json
import math
import re
from pathlib import Path
from urllib.parse import urlparse

HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
PLACEHOLDER_RE = re.compile(
    r"^(change[-_]?me|changeme|secret|password|example|your[-_]|placeholder|todo|test|dummy|romm|123456|0{16,})",
    re.IGNORECASE,
)


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts: dict[str, int] = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def parse_env(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export ") or line.startswith("export\t"):
            line = re.sub(r"^export\s+", "", line, count=1)
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not key:
            continue
        if val and val[0] in ("'", '"'):
            q = val[0]
            buf = []
            i = 1
            closed = False
            while i < len(val):
                ch = val[i]
                if q == '"' and ch == "\\" and i + 1 < len(val):
                    nxt = val[i + 1]
                    buf.append({"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}.get(nxt, "\\" + nxt))
                    i += 2
                    continue
                if ch == q:
                    closed = True
                    break
                buf.append(ch)
                i += 1
            val = "".join(buf) if closed else re.split(r"\s+#", val, maxsplit=1)[0].strip()
        else:
            val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        env[key] = val
    return env


def is_loopback_host(host: str) -> bool:
    h = host.strip().lower().strip("[]")
    if h in ("localhost", "127.0.0.1", "::1", ""):
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


def audit_env(env: dict[str, str]) -> dict:
    findings: list[dict] = []

    def add(rule_id: str, severity: str, title: str, detail: str, remediation: str) -> None:
        findings.append({
            "id": rule_id,
            "severity": severity,
            "title": title,
            "detail": detail,
            "remediation": remediation,
        })

    # 1. ROMM_AUTH_SECRET_KEY (64 hex chars recommended by RomM docs)
    auth_key = env.get("ROMM_AUTH_SECRET_KEY", "")
    if not auth_key:
        add("ROM-001", "CRITICAL", "Missing ROMM_AUTH_SECRET_KEY", "JWT/session signing key is unset.", "Generate via `openssl rand -hex 32`.")
    elif not HEX64_RE.match(auth_key) or PLACEHOLDER_RE.search(auth_key) or shannon_entropy(auth_key) < 3.4:
        add("ROM-001", "CRITICAL", "Weak or non-hex64 ROMM_AUTH_SECRET_KEY", f"Length={len(auth_key)}, hex64={bool(HEX64_RE.match(auth_key))}, entropy={shannon_entropy(auth_key):.2f}.", "Replace with `openssl rand -hex 32`.")

    # 2. Database passwords & root password
    db_pw = env.get("DB_PASSWD", env.get("MARIADB_PASSWORD", ""))
    db_root = env.get("DB_ROOT_PASSWD", env.get("MARIADB_ROOT_PASSWORD", ""))
    if not db_pw or PLACEHOLDER_RE.search(db_pw) or len(db_pw) < 12:
        add("ROM-002", "HIGH", "Weak or missing DB_PASSWD", "Database application password is empty, short, or placeholder.", "Set a unique >=16-character random password.")
    if db_root and (PLACEHOLDER_RE.search(db_root) or len(db_root) < 12 or db_root == db_pw):
        add("ROM-003", "HIGH", "Weak or reused DB_ROOT_PASSWD", "Root DB password is weak or identical to DB_PASSWD.", "Use a distinct >=16-character random root password.")

    # 3. Remote DB without TLS
    db_host = env.get("DB_HOST", "localhost")
    db_ssl = env.get("DB_SSL_MODE", env.get("DB_SSL", "")).lower()
    if not is_loopback_host(db_host) and db_host not in ("romm-db", "mariadb", "db") and db_ssl in ("", "disable", "false", "0"):
        add("ROM-004", "HIGH", "Remote MariaDB/MySQL host without TLS", f"DB_HOST=`{db_host}` has no TLS setting enabled.", "Enable TLS verification for non-local database hosts.")

    # 4. ROMM_BASE_URL plaintext HTTP
    base_url = env.get("ROMM_BASE_URL", "")
    if base_url.lower().startswith("http://"):
        try:
            if not is_loopback_host(urlparse(base_url).hostname or ""):
                add("ROM-005", "HIGH", "Plaintext HTTP ROMM_BASE_URL on non-localhost", f"`{base_url}` transmits credentials and OIDC callbacks in cleartext.", "Serve RomM over HTTPS and update `ROMM_BASE_URL`.")
        except ValueError:
            add("ROM-005", "MEDIUM", "Malformed ROMM_BASE_URL", f"Could not parse ROMM_BASE_URL=`{base_url}`.", "Verify ROMM_BASE_URL URI syntax and use https://.")

    # 5. OIDC configuration
    if env.get("OIDC_ENABLED", "false").lower() in ("true", "1", "yes"):
        oidc_sec = env.get("OIDC_CLIENT_SECRET", "")
        oidc_srv = env.get("OIDC_SERVER_APPLICATION_URL", "")
        if not oidc_sec or PLACEHOLDER_RE.search(oidc_sec) or len(oidc_sec) < 16:
            add("ROM-006", "HIGH", "Weak or missing OIDC_CLIENT_SECRET", "OIDC is enabled without a strong client secret.", "Set the production secret issued by your identity provider.")
        if oidc_srv.lower().startswith("http://"):
            try:
                if not is_loopback_host(urlparse(oidc_srv).hostname or ""):
                    add("ROM-007", "HIGH", "Plaintext HTTP OIDC_SERVER_APPLICATION_URL", f"`{oidc_srv}` lacks TLS.", "Use `https://` for your OIDC server URL.")
            except ValueError:
                add("ROM-007", "MEDIUM", "Malformed OIDC_SERVER_APPLICATION_URL", f"Could not parse OIDC_SERVER_APPLICATION_URL=`{oidc_srv}`.", "Verify OIDC URL syntax and use https://.")

    # 6. External Redis without password
    redis_host = env.get("REDIS_HOST", "")
    redis_pw = env.get("REDIS_PASSWORD", "")
    if redis_host and not is_loopback_host(redis_host) and redis_host not in ("romm-redis", "redis") and (not redis_pw or PLACEHOLDER_RE.search(redis_pw)):
        add("ROM-008", "HIGH", "Remote Redis configured without strong REDIS_PASSWORD", f"REDIS_HOST=`{redis_host}` lacks authentication.", "Configure a strong `REDIS_PASSWORD` and restrict network access.")

    # 7. Third-party metadata API placeholder secrets
    for api_key in ("IGDB_CLIENT_SECRET", "SCREENSCRAPER_PASSWORD", "MOBYGAMES_API_KEY"):
        v = env.get(api_key, "")
        if v and PLACEHOLDER_RE.search(v):
            add("ROM-009", "MEDIUM", f"Placeholder credential in {api_key}", f"{api_key} appears to contain an example/placeholder value.", f"Set a real secret for `{api_key}` or unset it if unused.")

    sev_weight = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(sev_weight[f["severity"]] for f in findings))
    return {"service": "romm", "score": score, "finding_count": len(findings), "findings": findings}


def run_self_test() -> int:
    bad = parse_env(
        'export ROMM_AUTH_SECRET_KEY="changeme"\n'
        'DB_HOST=10.20.30.40\n'
        'DB_PASSWD=romm\n'
        'DB_ROOT_PASSWD=romm\n'
        'ROMM_BASE_URL=http://games.corp.local\n'
        'OIDC_ENABLED=true\n'
        'OIDC_CLIENT_SECRET=secret\n'
        'OIDC_SERVER_APPLICATION_URL=http://idp.corp.local\n'
        'REDIS_HOST=10.20.30.41\n'
        'IGDB_CLIENT_SECRET=your-igdb-secret\n'
    )
    rb = audit_env(bad)
    bad_ids = {f["id"] for f in rb["findings"]}
    expected = {f"ROM-{i:03d}" for i in range(1, 10)}
    assert expected == bad_ids, f"Mismatch: missing={expected - bad_ids}, extra={bad_ids - expected}"

    good = parse_env(
        'ROMM_AUTH_SECRET_KEY="1f2e3d4c5b6a798897a6b5c4d3e2f1091f2e3d4c5b6a798897a6b5c4d3e2f109"\n'
        'DB_HOST=10.20.30.40\n'
        'DB_SSL_MODE=verify_identity\n'
        'DB_PASSWD="R0mm!App#Pass9912"\n'
        'DB_ROOT_PASSWD="R0mm!Root#Admin7744"\n'
        'ROMM_BASE_URL=https://games.corp.local\n'
        'OIDC_ENABLED=true\n'
        'OIDC_CLIENT_SECRET="OidcProdClientSecret_928374651"\n'
        'OIDC_SERVER_APPLICATION_URL=https://idp.corp.local\n'
        'REDIS_HOST=10.20.30.41\n'
        'REDIS_PASSWORD="R3d1s!Romm#Secret42"\n'
    )
    rg = audit_env(good)
    assert rg["finding_count"] == 0 and rg["score"] == 100, f"Good config failed: {rg}"
    print(json.dumps({"status": "PASS", "bad_score": rb["score"], "bad_findings": sorted(bad_ids), "good_score": rg["score"]}, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="RomM .env offline security auditor")
    ap.add_argument("env_file", nargs="?", type=Path, help="Path to .env file")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.env_file:
        ap.error("Provide an env_file or --self-test")
    env = parse_env(args.env_file.read_text(encoding="utf-8"))
    print(json.dumps(audit_env(env), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
