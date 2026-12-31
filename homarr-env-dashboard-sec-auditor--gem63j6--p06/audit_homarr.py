#!/usr/bin/env python3
"""Offline security configuration auditor for Homarr (.env)."""
from __future__ import annotations
import argparse
import ipaddress
import json
import math
import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")
PLACEHOLDER_RE = re.compile(
    r"^(change[-_]?me|changeme|secret|password|example|your[-_]|placeholder|todo|test|dummy|homarr|0{16,}|123456)",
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

    # 1. SECRET_ENCRYPTION_KEY (Homarr requires 64-hex-char 256-bit key)
    enc_key = env.get("SECRET_ENCRYPTION_KEY", "")
    if not enc_key:
        add("HMR-001", "CRITICAL", "Missing SECRET_ENCRYPTION_KEY", "Integration secrets and API keys cannot be encrypted safely.", "Generate a 64-character hex key via `openssl rand -hex 32`.")
    elif not HEX64_RE.match(enc_key) or PLACEHOLDER_RE.search(enc_key) or shannon_entropy(enc_key) < 3.4:
        add("HMR-001", "CRITICAL", "Invalid or low-entropy SECRET_ENCRYPTION_KEY", f"Length={len(enc_key)}, hex64={bool(HEX64_RE.match(enc_key))}, entropy={shannon_entropy(enc_key):.2f}.", "Use exactly 64 cryptographically random hex characters (`openssl rand -hex 32`).")

    # 2. NODE_TLS_REJECT_UNAUTHORIZED=0
    if env.get("NODE_TLS_REJECT_UNAUTHORIZED", "1").strip() == "0":
        add("HMR-002", "CRITICAL", "Global Node.js TLS certificate verification disabled", "NODE_TLS_REJECT_UNAUTHORIZED=0 disables MITM protection for all outbound integrations.", "Remove this flag and mount custom CA certs via `NODE_EXTRA_CA_CERTS`.")

    # 3. DB_URL remote TLS & weak password
    db_url = env.get("DB_URL", "")
    if db_url.lower().startswith(("postgres://", "postgresql://", "mysql://")):
        try:
            u = urlparse(db_url)
            db_host = u.hostname or ""
            qs = parse_qs(u.query)
            sslmode = (qs.get("sslmode") or qs.get("ssl") or [""])[0].lower()
            if not is_loopback_host(db_host) and sslmode in ("", "disable", "false", "0", "allow", "prefer"):
                add("HMR-003", "HIGH", "Remote database connection without enforced TLS", f"DB host `{db_host}` has sslmode=`{sslmode or 'unset'}`.", "Enforce `sslmode=verify-full` (PostgreSQL) or `ssl=true` (MySQL).")
            if u.password and (PLACEHOLDER_RE.search(u.password) or len(u.password) < 12):
                add("HMR-004", "HIGH", "Weak database password in DB_URL", "Password is short or matches a placeholder string.", "Rotate to a unique >=16-char random password.")
        except ValueError:
            add("HMR-003", "MEDIUM", "Malformed DB_URL", "Could not parse DB_URL.", "Check URI syntax and percent-encode special characters.")

    # 4. External Redis without password / TLS
    if env.get("REDIS_IS_EXTERNAL", "false").lower() in ("true", "1", "yes"):
        redis_host = env.get("REDIS_HOST", "")
        redis_pw = env.get("REDIS_PASSWORD", "")
        if not redis_pw or PLACEHOLDER_RE.search(redis_pw):
            add("HMR-005", "HIGH", "External Redis enabled without strong REDIS_PASSWORD", f"External Redis `{redis_host or 'unspecified'}` lacks authentication.", "Set a strong `REDIS_PASSWORD` and enable TLS (`rediss://`).")

    # 5. Auth providers (OIDC/LDAP) secrets
    providers = [p.strip().lower() for p in env.get("AUTH_PROVIDERS", "credentials").split(",") if p.strip()]
    if "oidc" in providers:
        oidc_sec = env.get("AUTH_OIDC_CLIENT_SECRET", "")
        oidc_uri = env.get("AUTH_OIDC_URI", "")
        if not oidc_sec or PLACEHOLDER_RE.search(oidc_sec) or len(oidc_sec) < 16:
            add("HMR-006", "HIGH", "Weak or missing AUTH_OIDC_CLIENT_SECRET", "OIDC provider enabled with weak/empty client secret.", "Set the production OIDC client secret from your IdP.")
        if oidc_uri.lower().startswith("http://"):
            try:
                if not is_loopback_host(urlparse(oidc_uri).hostname or ""):
                    add("HMR-007", "HIGH", "Plaintext HTTP AUTH_OIDC_URI on non-localhost", f"OIDC URI `{oidc_uri}` transmits tokens over cleartext.", "Use `https://` for `AUTH_OIDC_URI`.")
            except ValueError:
                add("HMR-007", "MEDIUM", "Malformed AUTH_OIDC_URI", f"Could not parse AUTH_OIDC_URI=`{oidc_uri}`.", "Verify OIDC URI syntax and use https://.")
    if "ldap" in providers:
        ldap_uri = env.get("AUTH_LDAP_URI", "")
        ldap_pw = env.get("AUTH_LDAP_BIND_PASSWORD", "")
        if ldap_uri.lower().startswith("ldap://"):
            try:
                if not is_loopback_host(urlparse(ldap_uri).hostname or ""):
                    add("HMR-008", "HIGH", "Unencrypted LDAP URI on remote host", f"`{ldap_uri}` sends bind credentials in plaintext.", "Switch to `ldaps://` or enforce StartTLS.")
            except ValueError:
                add("HMR-008", "MEDIUM", "Malformed AUTH_LDAP_URI", f"Could not parse AUTH_LDAP_URI=`{ldap_uri}`.", "Verify LDAP URI syntax and use ldaps://.")
        if not ldap_pw or PLACEHOLDER_RE.search(ldap_pw):
            add("HMR-009", "HIGH", "Weak or missing AUTH_LDAP_BIND_PASSWORD", "LDAP bind password is empty or placeholder.", "Set a dedicated read-only service account password.")

    # 6. NEXTAUTH_URL / AUTH_URL plaintext HTTP
    for url_key in ("NEXTAUTH_URL", "AUTH_URL"):
        val = env.get(url_key, "")
        if val.lower().startswith("http://"):
            try:
                if not is_loopback_host(urlparse(val).hostname or ""):
                    add("HMR-010", "MEDIUM", f"Plaintext HTTP {url_key} on non-localhost", f"{url_key}=`{val}` disables Secure cookie guarantees.", f"Serve Homarr behind HTTPS and set `{url_key}=https://...`.")
            except ValueError:
                add("HMR-010", "MEDIUM", f"Malformed {url_key}", f"Could not parse {url_key}=`{val}`.", f"Verify `{url_key}` URI syntax and use https://.")

    sev_weight = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(sev_weight[f["severity"]] for f in findings))
    return {"service": "homarr", "score": score, "finding_count": len(findings), "findings": findings}


def run_self_test() -> int:
    bad = parse_env(
        'export SECRET_ENCRYPTION_KEY="0000000000000000000000000000000000000000000000000000000000000000"\n'
        'NODE_TLS_REJECT_UNAUTHORIZED=0\n'
        'DB_URL="postgresql://homarr:changeme@pg.corp.local:5432/homarr"\n'
        'REDIS_IS_EXTERNAL=true\n'
        'REDIS_HOST=redis.corp.local\n'
        'AUTH_PROVIDERS=oidc,ldap\n'
        'AUTH_OIDC_URI=http://sso.corp.local\n'
        'AUTH_OIDC_CLIENT_SECRET=secret\n'
        'AUTH_LDAP_URI=ldap://ad.corp.local:389\n'
        'AUTH_LDAP_BIND_PASSWORD=password\n'
        'NEXTAUTH_URL=http://dash.corp.local\n'
    )
    rb = audit_env(bad)
    bad_ids = {f["id"] for f in rb["findings"]}
    expected = {f"HMR-{i:03d}" for i in range(1, 11)}
    assert expected == bad_ids, f"Mismatch: missing={expected - bad_ids}, extra={bad_ids - expected}"

    good = parse_env(
        'SECRET_ENCRYPTION_KEY="a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90"\n'
        'DB_URL="postgresql://homarr:Str0ng!Pass_9921@pg.corp.local:5432/homarr?sslmode=verify-full"\n'
        'REDIS_IS_EXTERNAL=true\n'
        'REDIS_HOST=redis.corp.local\n'
        'REDIS_PASSWORD="R3d1s!Strong#Password98"\n'
        'AUTH_PROVIDERS=oidc\n'
        'AUTH_OIDC_URI=https://sso.corp.local\n'
        'AUTH_OIDC_CLIENT_SECRET="Oidc#ProdSecretValue_987654321"\n'
        'NEXTAUTH_URL=https://dash.corp.local\n'
    )
    rg = audit_env(good)
    assert rg["finding_count"] == 0 and rg["score"] == 100, f"Good config failed: {rg}"
    print(json.dumps({"status": "PASS", "bad_score": rb["score"], "bad_findings": sorted(bad_ids), "good_score": rg["score"]}, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Homarr .env offline security auditor")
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
