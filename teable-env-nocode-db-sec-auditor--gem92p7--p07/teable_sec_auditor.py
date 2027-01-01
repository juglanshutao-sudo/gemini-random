#!/usr/bin/env python3
"""Offline Teable .env No-Code Database Security Auditor CLI."""
import argparse
import json
import re
import sys
from urllib.parse import parse_qs, urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "postgres", "redis", "teable-db"}
WEAK_SECRETS = {"secret", "changeme", "teable", "password", "default", "replace_this_secret", "123456"}


def strip_value(v: str) -> str:
    """Quote-aware value unquoting and inline comment stripping."""
    v = v.strip()
    if not v:
        return ""
    if v[0] in ('"', "'"):
        q = v[0]
        m = re.match(rf"^{q}((?:\\.|[^{q}])*){q}(?:\s+#.*)?$", v)
        if m:
            return m.group(1)
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()


def is_env_placeholder(v: str) -> bool:
    return bool(re.match(r"^\$\{[A-Za-z_][A-Za-z0-9_:-]*\}$", v))


def parse_dotenv(text: str):
    env = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("export "):
            s = s[7:].strip()
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", s)
        if not m:
            continue
        k, v = m.group(1), strip_value(m.group(2))
        env[k] = (v, lineno)
    return env


def audit_teable(text: str):
    env = parse_dotenv(text)
    findings = []

    def add(rule_id, severity, line, message, remediation):
        findings.append({"rule_id": rule_id, "severity": severity, "line": line, "message": message, "remediation": remediation})

    # 1. SECRET_KEY strength
    if "SECRET_KEY" not in env:
        add("TB-001", "CRITICAL", 1, "Missing `SECRET_KEY` for session/JWT signing.",
            "Set `SECRET_KEY` to at least 32 random hex/base64 characters.")
    else:
        val, ln = env["SECRET_KEY"]
        if not is_env_placeholder(val) and (val.lower() in WEAK_SECRETS or len(val) < 32):
            add("TB-001", "CRITICAL", ln, f"Weak or default `SECRET_KEY` (len={len(val)}).",
                "Generate a >= 32-char cryptographically random `SECRET_KEY`.")

    # 2. PUBLIC_ORIGIN plaintext HTTP
    if "PUBLIC_ORIGIN" in env:
        val, ln = env["PUBLIC_ORIGIN"]
        try:
            u = urlparse(val)
            if u.scheme == "http" and (u.hostname or "").lower() not in LOCAL_HOSTS:
                add("TB-002", "HIGH", ln, f"Non-local `PUBLIC_ORIGIN` uses plaintext HTTP (`{val}`).",
                    "Serve Teable over HTTPS and set `PUBLIC_ORIGIN=https://...`.")
        except ValueError:
            add("TB-002", "MEDIUM", ln, "Malformed `PUBLIC_ORIGIN`.", "Use a valid HTTPS origin.")

    # 3. PRISMA_DATABASE_URL remote without SSL (query-parsed)
    if "PRISMA_DATABASE_URL" in env:
        val, ln = env["PRISMA_DATABASE_URL"]
        if val and not is_env_placeholder(val):
            try:
                u = urlparse(val)
                host = (u.hostname or "").lower()
                if u.scheme.startswith("postgres") and host and host not in LOCAL_HOSTS:
                    qs = parse_qs(u.query)
                    sslmodes = [m.lower() for m in qs.get("sslmode", [])]
                    if not any(m in ("require", "verify-ca", "verify-full") for m in sslmodes):
                        add("TB-003", "HIGH", ln, "Remote `PRISMA_DATABASE_URL` lacks `sslmode=require/verify-full`.",
                            "Append `sslmode=verify-full` to `PRISMA_DATABASE_URL`.")
            except ValueError:
                add("TB-003", "MEDIUM", ln, "Malformed `PRISMA_DATABASE_URL`.", "Validate database URI.")

    # 4. BACKEND_CACHE_REDIS_URI without auth or TLS on remote host
    if "BACKEND_CACHE_REDIS_URI" in env:
        val, ln = env["BACKEND_CACHE_REDIS_URI"]
        if val and not is_env_placeholder(val):
            try:
                u = urlparse(val)
                host = (u.hostname or "").lower()
                if host and host not in LOCAL_HOSTS:
                    if not u.password:
                        add("TB-004", "HIGH", ln, "Remote Redis cache URI lacks authentication password.",
                            "Require Redis AUTH password in `BACKEND_CACHE_REDIS_URI`.")
                    if u.scheme == "redis":
                        add("TB-005", "MEDIUM", ln, "Remote Redis cache URI uses plaintext `redis://` instead of `rediss://`.",
                            "Use TLS (`rediss://`) for remote Redis.")
            except ValueError:
                add("TB-004", "MEDIUM", ln, "Malformed `BACKEND_CACHE_REDIS_URI`.", "Provide a valid rediss:// URI.")

    # 5. Unrestricted signup
    if "ENABLE_SIGNUP" in env and env["ENABLE_SIGNUP"][0].lower() in ("true", "1", "yes"):
        add("TB-006", "MEDIUM", env["ENABLE_SIGNUP"][1], "`ENABLE_SIGNUP=true` allows open self-registration.",
            "Disable open signup (`ENABLE_SIGNUP=false`) and use invite-only or SSO provisioning.")

    # 6. Plaintext S3 storage endpoint (hostname-parsed to prevent path substring bypass)
    if "BACKEND_STORAGE_MINIO_ENDPOINT" in env:
        val, ln = env["BACKEND_STORAGE_MINIO_ENDPOINT"]
        try:
            u = urlparse(val)
            if u.scheme == "http" and (u.hostname or "").lower() not in LOCAL_HOSTS:
                add("TB-007", "HIGH", ln, f"Plaintext HTTP MinIO/S3 endpoint `{val}`.",
                    "Use HTTPS for remote object storage endpoints.")
        except ValueError:
            add("TB-007", "MEDIUM", ln, "Malformed `BACKEND_STORAGE_MINIO_ENDPOINT`.", "Provide a valid HTTPS endpoint.")

    # 7. Weak S3/MinIO secret key
    if "BACKEND_STORAGE_MINIO_SECRET_KEY" in env:
        val, ln = env["BACKEND_STORAGE_MINIO_SECRET_KEY"]
        if not is_env_placeholder(val) and (val.lower() in WEAK_SECRETS or len(val) < 16):
            add("TB-008", "HIGH", ln, "Weak or placeholder `BACKEND_STORAGE_MINIO_SECRET_KEY`.",
                "Use a high-entropy object storage secret key (>= 24 chars).")

    score = max(0, 100 - sum({"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}.get(f["severity"], 5) for f in findings))
    return {"tool": "teable-env-nocode-db-sec-auditor", "score": score, "findings_count": len(findings), "findings": findings}


def _self_test():
    bad = """
SECRET_KEY="replace_this_secret" # default
PUBLIC_ORIGIN=http://tables.example.com
PRISMA_DATABASE_URL=postgresql://teable:pass@pg.example.com:5432/teable
BACKEND_CACHE_REDIS_URI=redis://redis.example.com:6379/0
ENABLE_SIGNUP=true
BACKEND_STORAGE_MINIO_ENDPOINT=http://evil.com/localhost/bucket
BACKEND_STORAGE_MINIO_SECRET_KEY="changeme" # dev
"""
    good = """
SECRET_KEY=${TEABLE_SECRET_KEY}
PUBLIC_ORIGIN=https://tables.example.com
PRISMA_DATABASE_URL=postgresql://teable:StrongPass123@pg.example.com:5432/teable?sslmode=verify-full
BACKEND_CACHE_REDIS_URI=rediss://:RedisAuthPass99@redis.example.com:6379/0
ENABLE_SIGNUP=false
BACKEND_STORAGE_MINIO_ENDPOINT=https://minio.example.com:9000
BACKEND_STORAGE_MINIO_SECRET_KEY=${MINIO_SECRET_KEY}
"""
    rb = audit_teable(bad)
    rg = audit_teable(good)
    ids = {f["rule_id"] for f in rb["findings"]}
    assert {"TB-001", "TB-002", "TB-003", "TB-004", "TB-005", "TB-006", "TB-007", "TB-008"}.issubset(ids), ids
    assert rg["findings_count"] == 0 and rg["score"] == 100, rg
    print(f"TEABLE AUDITOR SELF-TEST PASS: bad_findings={rb['findings_count']} score={rb['score']}, secure_findings=0 score=100")


def main():
    ap = argparse.ArgumentParser(description="Offline Teable .env No-Code DB Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to Teable .env file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        _self_test()
        return
    if not args.file:
        ap.error("Provide a file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_teable(f.read())
    print(json.dumps(res, indent=2))
    sys.exit(1 if any(x["severity"] in ("CRITICAL", "HIGH") for x in res["findings"]) else 0)


if __name__ == "__main__":
    main()
