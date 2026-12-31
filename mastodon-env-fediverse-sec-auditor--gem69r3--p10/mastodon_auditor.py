#!/usr/bin/env python3
"""Mastodon .env.production Fediverse Security Auditor (P10)."""
import argparse
import ipaddress
import json
import re
from pathlib import Path
from urllib.parse import urlparse

DANGEROUS_NETS = [
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::/128"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


def parse_dotenv(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if v and v[0] in ("'", '"'):
            q = v[0]
            buf = []
            i = 1
            while i < len(v):
                ch = v[i]
                if q == '"' and ch == "\\" and i + 1 < len(v):
                    buf.append(v[i + 1])
                    i += 2
                    continue
                if ch == q:
                    break
                buf.append(ch)
                i += 1
            v = "".join(buf)
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        out[k] = v
    return out


def _cidr_is_ssrf_risk(token: str) -> bool:
    t = token.strip()
    if not t:
        return False
    try:
        net = ipaddress.ip_network(t, strict=False)
    except ValueError:
        return True
    if net.prefixlen == 0:
        return True
    for bad in DANGEROUS_NETS:
        if net.version == bad.version and net.overlaps(bad):
            return True
    return False


def audit_mastodon(text: str) -> dict:
    env = parse_dotenv(text)
    findings = []

    def add(rid: str, sev: str, msg: str, fix: str):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # MST-01: Weak, all-zero, missing, or duplicate SECRET_KEY_BASE / OTP_SECRET
    skb = env.get("SECRET_KEY_BASE", "")
    otp = env.get("OTP_SECRET", "")
    for k, val in (("SECRET_KEY_BASE", skb), ("OTP_SECRET", otp)):
        if len(val) < 64 or not re.fullmatch(r"[0-9a-fA-F]+", val) or set(val) == {"0"}:
            add("MST-01", "CRITICAL", f"{k} is missing, short (<64 hex chars), all-zero, or non-hex.", f"Generate with `RAILS_ENV=production bundle exec rake secret` for {k}.")
    if skb and otp and skb == otp:
        add("MST-01", "CRITICAL", "SECRET_KEY_BASE and OTP_SECRET are identical (key reuse).", "Generate two distinct 128-hex-char secrets for SECRET_KEY_BASE and OTP_SECRET.")

    # MST-02: Missing Active Record Encryption keys
    for k in ("ACTIVE_RECORD_ENCRYPTION_PRIMARY_KEY", "ACTIVE_RECORD_ENCRYPTION_DETERMINISTIC_KEY", "ACTIVE_RECORD_ENCRYPTION_KEY_DERIVATION_SALT"):
        if len(env.get(k, "")) < 32:
            add("MST-02", "HIGH", f"{k} is missing or shorter than 32 chars.", "Generate via `bin/rails db:encryption:init`.")
            break

    # MST-03: LOCAL_HTTPS disabled
    if env.get("LOCAL_HTTPS", "true").lower() in ("false", "0", "no"):
        add("MST-03", "HIGH", "LOCAL_HTTPS=false disables HTTPS federation and secure cookies.", "Set LOCAL_HTTPS=true.")

    # MST-04 / MST-05: SMTP TLS / OpenSSL verify disabled
    if env.get("SMTP_OPENSSL_VERIFY_MODE", "").lower() == "none":
        add("MST-04", "HIGH", "SMTP_OPENSSL_VERIFY_MODE=none disables SMTP certificate verification.", "Set SMTP_OPENSSL_VERIFY_MODE=peer.")
    if env.get("SMTP_ENABLE_STARTTLS", "auto").lower() in ("false", "never", "0"):
        add("MST-05", "HIGH", "SMTP_ENABLE_STARTTLS is disabled.", "Set SMTP_ENABLE_STARTTLS=always.")

    # MST-06: Redis without password (checks REDIS_URL and REDIS_HOST)
    r_url = env.get("REDIS_URL", "")
    r_url_has_pwd = False
    if r_url:
        try:
            r_url_has_pwd = bool(urlparse(r_url).password)
        except ValueError:
            r_url_has_pwd = False
    if (env.get("REDIS_HOST") or r_url) and not env.get("REDIS_PASSWORD") and not r_url_has_pwd:
        add("MST-06", "HIGH", "Redis configured without authentication password.", "Set REDIS_PASSWORD or authenticated REDIS_URL with non-empty password.")

    # MST-07: PostgreSQL weak password
    db_pass = env.get("DB_PASS", "")
    if db_pass and (len(db_pass) < 14 or db_pass.lower() in ("postgres", "mastodon", "password", "changeme")):
        add("MST-07", "CRITICAL", "Weak or default DB_PASS detected.", "Use a >=24-char random PostgreSQL password.")

    # MST-08: S3 over plaintext HTTP
    if env.get("S3_ENABLED", "").lower() in ("true", "1") and env.get("S3_PROTOCOL", "https").lower() != "https":
        add("MST-08", "HIGH", "S3_PROTOCOL is not https.", "Set S3_PROTOCOL=https.")

    # MST-09: Authorized fetch (secure mode) disabled
    if env.get("AUTHORIZED_FETCH", "").lower() not in ("true", "1"):
        add("MST-09", "LOW", "AUTHORIZED_FETCH is not enabled.", "Consider AUTHORIZED_FETCH=true to require signed ActivityPub GETs.")

    # MST-10: Overly broad ALLOWED_PRIVATE_ADDRESSES (CIDR/IPv6 aware)
    apa = env.get("ALLOWED_PRIVATE_ADDRESSES", "")
    if apa:
        risky = [tok.strip() for tok in apa.split(",") if _cidr_is_ssrf_risk(tok)]
        if risky:
            add("MST-10", "CRITICAL", f"ALLOWED_PRIVATE_ADDRESSES contains SSRF-risk ranges ({', '.join(risky)}).", "Remove loopback/private/link-local/wildcard IPv4 & IPv6 CIDRs from ALLOWED_PRIVATE_ADDRESSES.")

    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    bad = """
    SECRET_KEY_BASE=short
    OTP_SECRET=short
    LOCAL_HTTPS=false
    SMTP_OPENSSL_VERIFY_MODE=none
    SMTP_ENABLE_STARTTLS=never
    REDIS_URL=redis://127.0.0.1:6379/0
    DB_PASS=mastodon
    S3_ENABLED=1
    S3_PROTOCOL=http
    ALLOWED_PRIVATE_ADDRESSES=::1/128,169.254.0.0/16,10.0.0.0/8
    """
    r_bad = audit_mastodon(bad)
    assert r_bad["finding_count"] >= 10 and r_bad["score"] == 0, f"Expected >=10 findings, got {r_bad}"

    hex64_a = "a1b2c3d4" * 16
    hex64_b = "f9e8d7c6" * 16
    good = f"""
    SECRET_KEY_BASE={hex64_a}
    OTP_SECRET={hex64_b}
    ACTIVE_RECORD_ENCRYPTION_PRIMARY_KEY=K9mP2qR7vL4nW8zX1tY6bC3fH5jD0sA2
    ACTIVE_RECORD_ENCRYPTION_DETERMINISTIC_KEY=M4nR8wZ1tY6bC3fH5jD0sA2K9mP2qR7v
    ACTIVE_RECORD_ENCRYPTION_KEY_DERIVATION_SALT=Z1tY6bC3fH5jD0sA2K9mP2qR7vL4nW8z
    LOCAL_HTTPS=true
    SMTP_OPENSSL_VERIFY_MODE=peer
    SMTP_ENABLE_STARTTLS=always
    REDIS_HOST=127.0.0.1
    REDIS_PASSWORD="R9#vK2mP7qL4nW8zX1tY6bC3" # inline comment
    DB_PASS="P9#vK2mP7qL4nW8zX1tY6bC3"
    S3_ENABLED=true
    S3_PROTOCOL=https
    AUTHORIZED_FETCH=true
    """
    r_ok = audit_mastodon(good)
    assert r_ok["finding_count"] == 0 and r_ok["score"] == 100, f"Expected clean audit, got {r_ok}"
    print(f"MASTODON SELF-TEST PASS: bad_findings={r_bad['finding_count']} (score={r_bad['score']}), ok_findings={r_ok['finding_count']} (score={r_ok['score']})")


def main():
    ap = argparse.ArgumentParser(description="Mastodon .env.production security auditor")
    ap.add_argument("path", nargs="?", help="Path to .env.production")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    txt = Path(args.path).read_text(encoding="utf-8") if args.path else ""
    print(json.dumps(audit_mastodon(txt), indent=2))


if __name__ == "__main__":
    main()
