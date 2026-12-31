#!/usr/bin/env python3
"""Offline security configuration auditor for Readeck (config.toml and .env)."""
from __future__ import annotations
import argparse
import ipaddress
import json
import math
import re
import sys
import tomllib
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PLACEHOLDER_PATTERNS = re.compile(
    r"(?:^|[^a-z0-9])(change[-_]?me|changeme|secret|password|example|your[-_]|placeholder|todo|test|dummy|readeck|123456|000000|abcdef)(?:$|[^a-z0-9])",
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


def is_wildcard_host(host: str) -> bool:
    h = host.strip().lower().strip("[]")
    return h in ("0.0.0.0", "::", "*")


def audit_config(env: dict[str, str] | None = None, toml_data: dict | None = None) -> dict:
    env = env or {}
    toml_data = toml_data or {}
    findings: list[dict] = []

    def add(rule_id: str, severity: str, title: str, detail: str, remediation: str) -> None:
        findings.append({
            "id": rule_id,
            "severity": severity,
            "title": title,
            "detail": detail,
            "remediation": remediation,
        })

    main_sec = toml_data.get("main", {}) if isinstance(toml_data.get("main"), dict) else {}
    srv_sec = toml_data.get("server", {}) if isinstance(toml_data.get("server"), dict) else {}
    db_sec = toml_data.get("database", {}) if isinstance(toml_data.get("database"), dict) else {}
    mail_sec = toml_data.get("mail", {}) if isinstance(toml_data.get("mail"), dict) else {}

    # 1. Secret key
    secret = env.get("READECK_SECRET_KEY", str(main_sec.get("secret_key", "")))
    if not secret:
        add("RDK-001", "CRITICAL", "Missing READECK_SECRET_KEY", "No secret_key configured for session/token signing.", "Generate a >=32-byte random hex or base64 secret via `openssl rand -hex 32`.")
    elif PLACEHOLDER_PATTERNS.search(secret) or len(secret) < 32 or shannon_entropy(secret) < 3.5:
        add("RDK-001", "HIGH", "Weak or placeholder READECK_SECRET_KEY", f"secret_key length={len(secret)}, entropy={shannon_entropy(secret):.2f} bits/char.", "Replace with a cryptographically random 32+ byte secret.")

    # 2. Server bind host & allowed_hosts
    host = env.get("READECK_SERVER_HOST", str(srv_sec.get("host", "127.0.0.1")))
    allowed_hosts = env.get("READECK_ALLOWED_HOSTS", srv_sec.get("allowed_hosts", ""))
    if isinstance(allowed_hosts, list):
        allowed_list = [str(x).strip() for x in allowed_hosts if str(x).strip()]
    else:
        allowed_list = [x.strip() for x in str(allowed_hosts).split(",") if x.strip()]

    if is_wildcard_host(host):
        add("RDK-002", "MEDIUM", "Wildcard listen address (0.0.0.0 / ::)", f"Server binds directly to `{host}`.", "Bind to `127.0.0.1` behind a TLS reverse proxy unless container bridge isolation is enforced.")
    if not allowed_list or "*" in allowed_list:
        add("RDK-003", "HIGH", "Unrestricted or missing allowed_hosts", f"allowed_hosts={allowed_list or 'empty'} permits Host header spoofing.", "Set explicit domain(s) in `READECK_ALLOWED_HOSTS` / `[server].allowed_hosts`.")

    # 3. Reverse proxy X-Forwarded trust
    use_xfwd = env.get("READECK_USE_X_FORWARDED", str(srv_sec.get("use_x_forwarded", "false"))).lower()
    trusted_proxies = env.get("READECK_TRUSTED_PROXIES", srv_sec.get("trusted_proxies", ""))
    tp_str = str(trusted_proxies)
    if use_xfwd in ("true", "1", "yes") and (not trusted_proxies or any(w in tp_str for w in ("*", "0.0.0.0/0", "::/0"))):
        add("RDK-004", "HIGH", "X-Forwarded headers trusted without trusted_proxies restriction", "Arbitrary clients can spoof IP/Host/Proto headers.", "Restrict `trusted_proxies` to your reverse proxy CIDR (e.g., `127.0.0.1/32`).")

    # 4. Database DSN TLS & credentials
    db_src = env.get("READECK_DATABASE_SOURCE", str(db_sec.get("source", "")))
    if db_src.lower().startswith(("postgres://", "postgresql://")):
        try:
            u = urlparse(db_src)
            db_host = u.hostname or ""
            qs = parse_qs(u.query)
            sslmode = (qs.get("sslmode") or [""])[0].lower()
            if not is_loopback_host(db_host) and sslmode in ("", "disable", "allow", "prefer"):
                add("RDK-005", "HIGH", "Remote PostgreSQL connection without enforced TLS", f"Host `{db_host}` uses sslmode=`{sslmode or 'unset'}`.", "Append `?sslmode=verify-full` (or at minimum `require`) to `READECK_DATABASE_SOURCE`.")
            if u.password and (PLACEHOLDER_PATTERNS.search(u.password) or len(u.password) < 12):
                add("RDK-006", "HIGH", "Weak PostgreSQL password in DSN", "Database password is short or matches a placeholder pattern.", "Use a unique >=16-character random password.")
        except ValueError:
            add("RDK-005", "MEDIUM", "Malformed database DSN", "Unable to parse `READECK_DATABASE_SOURCE` as URL.", "Verify PostgreSQL URI syntax.")

    # 5. Mail / SMTP TLS & encryption
    mail_host = env.get("READECK_MAIL_HOST", str(mail_sec.get("host", "")))
    mail_enc = env.get("READECK_MAIL_ENCRYPTION", str(mail_sec.get("encryption", ""))).lower()
    mail_pw = env.get("READECK_MAIL_PASSWORD", str(mail_sec.get("password", "")))
    if mail_host and not is_loopback_host(mail_host) and mail_enc in ("none", ""):
        add("RDK-007", "MEDIUM", "SMTP encryption not enforced on remote mail server", f"Mail host `{mail_host}` has encryption=`{mail_enc or 'unset'}`.", "Set `READECK_MAIL_ENCRYPTION=starttls` or `ssltls`.")
    if mail_pw and PLACEHOLDER_PATTERNS.search(mail_pw):
        add("RDK-008", "MEDIUM", "Placeholder SMTP password detected", "Mail password looks like an example/default string.", "Set a real app-specific SMTP credential.")

    # 6. Debug logging
    log_level = env.get("READECK_LOG_LEVEL", str(main_sec.get("log_level", "info"))).lower()
    if log_level in ("debug", "trace"):
        add("RDK-009", "LOW", "Verbose debug logging enabled", f"log_level=`{log_level}` may log sensitive request/token metadata.", "Set `READECK_LOG_LEVEL=info` or `warn` in production.")

    sev_weight = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(sev_weight[f["severity"]] for f in findings))
    return {"service": "readeck", "score": score, "finding_count": len(findings), "findings": findings}


def run_self_test() -> int:
    bad_env = parse_env(
        'export READECK_SECRET_KEY="changeme"\n'
        'READECK_SERVER_HOST=0.0.0.0 # wildcard\n'
        'READECK_USE_X_FORWARDED=true\n'
        'READECK_DATABASE_SOURCE="postgres://readeck:password@db.internal:5432/readeck?sslmode=disable"\n'
        'READECK_MAIL_HOST=smtp.example.com\n'
        'READECK_MAIL_ENCRYPTION=none\n'
        'READECK_MAIL_PASSWORD="changeme" # inline comment\n'
        'READECK_LOG_LEVEL=debug\n'
    )
    r_bad = audit_config(env=bad_env)
    bad_ids = {f["id"] for f in r_bad["findings"]}
    expected_bad = {"RDK-001", "RDK-002", "RDK-003", "RDK-004", "RDK-005", "RDK-006", "RDK-007", "RDK-008", "RDK-009"}
    assert expected_bad.issubset(bad_ids), f"Missing expected bad findings: {expected_bad - bad_ids}"

    good_toml = tomllib.loads(
        '[main]\n'
        'secret_key = "9f8e7d6c5b4a39281716151413121110a9b8c7d6e5f4a3b2c1d0e9f8a7b6c5d4"\n'
        'log_level = "info"\n'
        '[server]\n'
        'host = "127.0.0.1"\n'
        'allowed_hosts = ["read.example.org"]\n'
        'use_x_forwarded = true\n'
        'trusted_proxies = ["127.0.0.1/32"]\n'
        '[database]\n'
        'source = "postgres://readeck:K9!vX2_pQ8mL4zR7@db.internal:5432/readeck?sslmode=verify-full"\n'
        '[mail]\n'
        'host = "smtp.example.org"\n'
        'encryption = "starttls"\n'
    )
    r_good = audit_config(toml_data=good_toml)
    assert r_good["finding_count"] == 0 and r_good["score"] == 100, f"Hardened config failed: {r_good}"
    print(json.dumps({"status": "PASS", "bad_score": r_bad["score"], "bad_findings": sorted(bad_ids), "good_score": r_good["score"]}, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Readeck config.toml & .env offline security auditor")
    ap.add_argument("--env", type=Path, help="Path to .env file")
    ap.add_argument("--toml", type=Path, help="Path to config.toml file")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    env = parse_env(args.env.read_text(encoding="utf-8")) if args.env else {}
    toml_data = tomllib.loads(args.toml.read_text(encoding="utf-8")) if args.toml else {}
    print(json.dumps(audit_config(env=env, toml_data=toml_data), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
