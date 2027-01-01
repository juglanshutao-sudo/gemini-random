#!/usr/bin/env python3
"""Dawarich self-hosted GPS location history .env security auditor."""
import argparse
import json
from urllib.parse import urlparse


def strip_inline_comment(val: str) -> str:
    val = val.strip()
    if not val:
        return ""
    if val[0] in ("'", '"'):
        q = val[0]
        out = []
        esc = False
        for ch in val[1:]:
            if esc:
                out.append(ch)
                esc = False
            elif ch == "\\" and q == '"':
                esc = True
            elif ch == q:
                break
            else:
                out.append(ch)
        return "".join(out)
    for i, ch in enumerate(val):
        if ch == "#" and (i == 0 or val[i - 1].isspace()):
            return val[:i].strip()
    return val


def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export ") or line.startswith("export\t"):
            line = line[6:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if not k:
            continue
        env[k] = strip_inline_comment(v)
    return env


def is_truthy(val: str) -> bool:
    return str(val).strip().lower() in ("1", "true", "yes", "on")


def is_weak_secret(val: str, min_len: int = 16) -> bool:
    v = val.strip()
    if len(v) < min_len:
        return True
    low = v.lower()
    weak_tokens = ("changeme", "password", "secret", "example", "default", "admin", "123456", "dawarich")
    if low in weak_tokens:
        return True
    if len(v) >= 20 and len(set(v)) >= 12:
        return False
    return any(tok in low for tok in weak_tokens)


def normalize_host(tok: str) -> str:
    h = tok.strip().lower()
    if not h:
        return ""
    if h.startswith("["):
        end = h.find("]")
        return h[1:end] if end != -1 else h.strip("[]")
    if h.count(":") == 1:
        return h.split(":", 1)[0]
    return h


def audit_env(text: str) -> dict:
    env = parse_env(text)
    findings = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({"rule_id": rule_id, "severity": severity, "key": key, "message": message, "remediation": remediation})

    # DW001: Weak, low-diversity, or missing SECRET_KEY_BASE
    skb = env.get("SECRET_KEY_BASE", "").strip()
    if len(skb) < 64 or len(set(skb)) < 10 or is_weak_secret(skb, 32):
        add("DW001", "CRITICAL", "SECRET_KEY_BASE",
            "Rails SECRET_KEY_BASE is missing, low-entropy, weak, or shorter than 64 characters.",
            "Generate a 128-char hex secret via `openssl rand -hex 64`.")

    # DW002: RAILS_ENV not production
    rails_env = env.get("RAILS_ENV", "production").lower()
    if rails_env != "production":
        add("DW002", "HIGH", "RAILS_ENV",
            f"RAILS_ENV is set to '{rails_env}' instead of 'production', risking verbose stack traces and relaxed security.",
            "Set RAILS_ENV=production for deployed instances.")

    # DW003 & DW004: Parse APPLICATION_HOSTS per comma-separated host token
    proto = env.get("APPLICATION_PROTOCOL", "http").lower()
    hosts_raw = env.get("APPLICATION_HOSTS", "")
    host_tokens = [normalize_host(h) for h in hosts_raw.split(",") if h.strip()]
    non_local_host = any(h not in ("localhost", "127.0.0.1", "::1") for h in host_tokens)
    if proto != "https" and non_local_host:
        add("DW003", "HIGH", "APPLICATION_PROTOCOL",
            f"APPLICATION_PROTOCOL='{proto}' with public host(s) '{hosts_raw}' exposes GPS coordinates and session cookies.",
            "Terminate TLS at your reverse proxy and set APPLICATION_PROTOCOL=https.")

    if any(h in ("*", "0.0.0.0", "::") or "*" in h for h in host_tokens):
        add("DW004", "HIGH", "APPLICATION_HOSTS",
            "Wildcard or 0.0.0.0/:: in APPLICATION_HOSTS weakens Rails Host Header Authorization.",
            "List only explicit trusted hostnames in APPLICATION_HOSTS.")

    # DW005: Weak database password
    db_pass = env.get("DATABASE_PASSWORD", "")
    if not db_pass or is_weak_secret(db_pass, 16):
        add("DW005", "CRITICAL", "DATABASE_PASSWORD",
            "DATABASE_PASSWORD is missing, short (<16 chars), or uses a default/weak token.",
            "Set a high-entropy PostgreSQL/PostGIS password (>=20 chars).")

    # DW006: Redis without authentication or with weak password on non-loopback host
    redis_url = env.get("REDIS_URL", "")
    if redis_url:
        try:
            ru = urlparse(redis_url)
            if not ru.password and ru.hostname not in ("localhost", "127.0.0.1", "::1"):
                add("DW006", "HIGH", "REDIS_URL",
                    f"Redis URL targets non-loopback host '{ru.hostname}' without a password.",
                    "Enable Redis AUTH/ACL and use rediss://:password@host:port/0.")
            elif ru.password and is_weak_secret(ru.password, 12):
                add("DW006", "HIGH", "REDIS_URL",
                    "Redis URL uses a weak or short authentication password.",
                    "Rotate the Redis password to a >=16-char random secret.")
        except ValueError:
            add("DW006", "MEDIUM", "REDIS_URL", "Malformed REDIS_URL.", "Use a valid redis:// or rediss:// URL.")

    # DW007: Open self-registration or demo mode enabled
    reg_on = is_truthy(env.get("SELF_HOSTED_REGISTRATION_ENABLED", ""))
    demo_on = is_truthy(env.get("DEMO_MODE", ""))
    if reg_on or demo_on:
        key_name = "SELF_HOSTED_REGISTRATION_ENABLED" if reg_on else "DEMO_MODE"
        add("DW007", "MEDIUM", key_name,
            "Open registration or DEMO_MODE is enabled on a private location-tracking instance.",
            "Disable SELF_HOSTED_REGISTRATION_ENABLED and DEMO_MODE after initial admin setup.")

    # DW008: Prometheus exporter bound to all interfaces
    prom_host = normalize_host(env.get("PROMETHEUS_EXPORTER_HOST", ""))
    if prom_host in ("0.0.0.0", "::"):
        add("DW008", "MEDIUM", "PROMETHEUS_EXPORTER_HOST",
            f"Prometheus metrics exporter binds to '{prom_host}' without authentication.",
            "Bind PROMETHEUS_EXPORTER_HOST to 127.0.0.1 or an internal scrape network.")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"tool": "dawarich-env-auditor", "score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    vuln = """
    SECRET_KEY_BASE=dawarich_secret_key
    RAILS_ENV=development
    APPLICATION_PROTOCOL=http
    APPLICATION_HOSTS=*,tracks.example.com
    DATABASE_PASSWORD=password
    REDIS_URL=redis://redis.internal:6379/0
    DEMO_MODE=true
    PROMETHEUS_EXPORTER_HOST=[::]
    """
    rv = audit_env(vuln)
    ids = {f["rule_id"] for f in rv["findings"]}
    assert {"DW001", "DW002", "DW003", "DW004", "DW005", "DW006", "DW007", "DW008"}.issubset(ids), f"Missing: {ids}"
    assert rv["score"] == 0

    hard = """
    SECRET_KEY_BASE=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6f5a4b3c2d1e0f9a8b
    RAILS_ENV=production
    APPLICATION_PROTOCOL=https
    APPLICATION_HOSTS=tracks.example.com,10.0.0.0
    DATABASE_PASSWORD=K9!mPx2$vLq8#nWz4@rTy7
    REDIS_URL=rediss://:R8!pQz3$wLm9_vNx5@redis.internal:6379/0
    SELF_HOSTED_REGISTRATION_ENABLED=false
    DEMO_MODE=false
    PROMETHEUS_EXPORTER_HOST=127.0.0.1
    """
    rh = audit_env(hard)
    assert rh["finding_count"] == 0 and rh["score"] == 100, f"Hardened unexpected: {rh}"

    # Verify localhost:3000 with http does not false-positive DW003
    local_dev = """
    SECRET_KEY_BASE=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6f5a4b3c2d1e0f9a8b
    RAILS_ENV=production
    APPLICATION_PROTOCOL=http
    APPLICATION_HOSTS=localhost:3000
    DATABASE_PASSWORD=K9!mPx2$vLq8#nWz4@rTy7
    """
    rl = audit_env(local_dev)
    assert rl["finding_count"] == 0, f"localhost:3000 false positive: {rl}"
    print(f"DAWARICH AUDITOR SELF-TEST PASS: vuln_findings={rv['finding_count']}, hardened_score={rh['score']}")


def main():
    ap = argparse.ArgumentParser(description="Audit Dawarich .env security configuration")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide an .env file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_env(fh.read())
    print(json.dumps(res, indent=2) if args.json else f"Score: {res['score']}/100 ({res['finding_count']} findings)")


if __name__ == "__main__":
    main()
