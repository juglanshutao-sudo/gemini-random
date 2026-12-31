#!/usr/bin/env python3
"""Zero-dependency static security auditor for Kutt URL shortener .env configuration."""
from __future__ import annotations
import argparse, json, re
from dataclasses import dataclass, asdict

@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str

def parse_env(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export\s+", "", line)
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and v[0] in ("'", '"') and v[-1] == v[0]:
            v = v[1:-1]
        else:
            # Strip unquoted inline comment (# preceded by whitespace)
            m = re.search(r"\s+#", v)
            if m:
                v = v[:m.start()].rstrip()
            if len(v) >= 2 and v[0] in ("'", '"') and v[-1] == v[0]:
                v = v[1:-1]
        env[k] = v
    return env

def audit_kutt_env(text: str) -> dict:
    env = parse_env(text)
    findings: list[Finding] = []

    jwt = env.get("JWT_SECRET", "")
    low_entropy = len(set(jwt)) < 10
    if len(jwt) < 32 or low_entropy or jwt.lower() in {"secret", "changeme", "your-jwt-secret", "kutt"}:
        findings.append(Finding(
            "KUT-001", "CRITICAL", "Missing, weak, or low-entropy JWT_SECRET",
            f"JWT_SECRET length={len(jwt)}, unique_chars={len(set(jwt))}",
            "Generate >=32-byte cryptographically random hex/base64 secret for JWT_SECRET."
        ))

    if env.get("DISALLOW_ANONYMOUS_LINKS", "false").lower() != "true":
        findings.append(Finding(
            "KUT-002", "HIGH", "Anonymous link creation allowed (open redirect/phishing abuse)",
            f"DISALLOW_ANONYMOUS_LINKS={env.get('DISALLOW_ANONYMOUS_LINKS', '<unset>')}",
            "Set DISALLOW_ANONYMOUS_LINKS=true on private/self-hosted instances."
        ))

    if env.get("DISALLOW_REGISTRATION", "false").lower() != "true":
        findings.append(Finding(
            "KUT-003", "MEDIUM", "Public user registration open",
            f"DISALLOW_REGISTRATION={env.get('DISALLOW_REGISTRATION', '<unset>')}",
            "Set DISALLOW_REGISTRATION=true unless public signups are intentionally required."
        ))

    if env.get("DB_SSL", "false").lower() != "true":
        findings.append(Finding(
            "KUT-004", "MEDIUM", "Database TLS (DB_SSL) disabled",
            f"DB_SSL={env.get('DB_SSL', '<unset>')}",
            "Enable DB_SSL=true for remote PostgreSQL/MySQL connections."
        ))

    if env.get("ENABLE_RATE_LIMIT", "false").lower() != "true":
        findings.append(Finding(
            "KUT-005", "HIGH", "Rate limiting disabled",
            f"ENABLE_RATE_LIMIT={env.get('ENABLE_RATE_LIMIT', '<unset>')}",
            "Set ENABLE_RATE_LIMIT=true and back with Redis (REDIS_ENABLED=true)."
        ))

    if env.get("REDIS_ENABLED", "false").lower() != "true":
        findings.append(Finding(
            "KUT-006", "LOW", "Redis caching/rate-limit store disabled",
            f"REDIS_ENABLED={env.get('REDIS_ENABLED', '<unset>')}",
            "Enable REDIS_ENABLED=true for distributed rate limiting."
        ))

    if env.get("CUSTOM_DOMAIN_USE_HTTPS", "false").lower() != "true":
        findings.append(Finding(
            "KUT-007", "MEDIUM", "Custom domains default to plaintext HTTP",
            f"CUSTOM_DOMAIN_USE_HTTPS={env.get('CUSTOM_DOMAIN_USE_HTTPS', '<unset>')}",
            "Set CUSTOM_DOMAIN_USE_HTTPS=true."
        ))

    if env.get("MAIL_SECURE", "false").lower() != "true":
        findings.append(Finding(
            "KUT-008", "MEDIUM", "SMTP transport TLS (MAIL_SECURE) disabled",
            f"MAIL_SECURE={env.get('MAIL_SECURE', '<unset>')}",
            "Set MAIL_SECURE=true for encrypted transactional mail."
        ))

    weights = {"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(weights[f.severity] for f in findings))
    return {"score": score, "count": len(findings), "findings": [asdict(f) for f in findings]}

INSECURE_ENV = """
PORT=3000
export JWT_SECRET=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa # low-entropy secret
DISALLOW_ANONYMOUS_LINKS=false
DISALLOW_REGISTRATION=false
DB_SSL=false
ENABLE_RATE_LIMIT=false
REDIS_ENABLED=false
CUSTOM_DOMAIN_USE_HTTPS=false
MAIL_SECURE=false
"""

HARDENED_ENV = """
PORT=3000
export JWT_SECRET="7b8c9d0e1f2a3b4c5d6e7f8091a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4" # prod key
DISALLOW_ANONYMOUS_LINKS=true # disallow anon
DISALLOW_REGISTRATION=true
DB_SSL=true
ENABLE_RATE_LIMIT=true
REDIS_ENABLED=true
CUSTOM_DOMAIN_USE_HTTPS=true
MAIL_SECURE=true
"""

def self_test() -> None:
    r_bad = audit_kutt_env(INSECURE_ENV)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {"KUT-001", "KUT-002", "KUT-003", "KUT-004", "KUT-005", "KUT-006", "KUT-007", "KUT-008"}
    assert ids == expected, f"Expected {expected}, got {ids}"
    r_good = audit_kutt_env(HARDENED_ENV)
    assert r_good["count"] == 0 and r_good["score"] == 100, f"Hardened failed: {r_good}"
    print(f"[PASS] P07 Kutt self-test: insecure={r_bad['count']} findings (score={r_bad['score']}), hardened=0 findings (score=100)")

def main() -> None:
    ap = argparse.ArgumentParser(description="Kutt URL shortener .env security auditor")
    ap.add_argument("file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.file:
        ap.error("Provide .env path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_kutt_env(f.read())
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Kutt Security Score: {res['score']}/100 ({res['count']} findings)")
        for item in res["findings"]:
            print(f"  [{item['severity']}] {item['rule_id']}: {item['title']} — {item['evidence']}")

if __name__ == "__main__":
    main()
