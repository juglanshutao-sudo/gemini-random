#!/usr/bin/env python3
"""Joplin Server Self-Hosted Notes Sync .env Security Configuration Auditor."""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse

SEV_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_PASS = {"", "joplin", "password", "postgres", "admin", "changeme", "secret", "123456", "joplin123"}

def parse_dotenv(text: str) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if not k:
            continue
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            q = v[0]
            v = v[1:-1]
            if q == '"':
                v = v.replace('\\"', '"').replace("\\\\", "\\")
        else:
            in_q = None
            out = []
            for i, ch in enumerate(v):
                if ch in ("'", '"') and (i == 0 or v[i - 1] != "\\"):
                    in_q = None if in_q == ch else (ch if in_q is None else in_q)
                if ch == "#" and in_q is None and (i == 0 or v[i - 1].isspace()):
                    break
                out.append(ch)
            v = "".join(out).strip()
        env[k.upper()] = v
    return env

def as_bool(val: str | None, default: bool = False) -> bool:
    if val is None or val == "":
        return default
    v = val.strip().lower()
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    return default

def is_local_host(host: str | None) -> bool:
    if not host:
        return False
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1")

def is_local_db_host(host: str | None) -> bool:
    if not host:
        return True
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1", "db", "postgres", "joplin-db")

def audit_env(env: Dict[str, str]) -> Dict[str, object]:
    findings: List[Dict[str, str]] = []
    def add(rule: str, sev: str, key: str, msg: str, fix: str) -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg, "remediation": fix})

    # 1. APP_BASE_URL HTTPS check
    base_url = env.get("APP_BASE_URL", "")
    if not base_url:
        add("JOP-001", "HIGH", "APP_BASE_URL",
            "APP_BASE_URL is unset; OAuth/email links and cookie origins may misbehave.",
            "Set APP_BASE_URL=https://notes.yourdomain.tld.")
    else:
        try:
            u = urlparse(base_url)
            if u.scheme not in ("http", "https") or not u.hostname:
                add("JOP-001", "HIGH", "APP_BASE_URL", "APP_BASE_URL is missing a valid scheme or hostname.", "Use a valid https:// URL.")
            elif u.scheme != "https" and not is_local_host(u.hostname):
                add("JOP-001", "CRITICAL", "APP_BASE_URL",
                    f"APP_BASE_URL uses insecure scheme '{u.scheme}' for external host '{u.hostname}'.",
                    "Serve Joplin Server over HTTPS and update APP_BASE_URL to https://.")
        except ValueError:
            add("JOP-001", "HIGH", "APP_BASE_URL", "APP_BASE_URL is malformed.", "Use a valid https:// URL.")

    # 2. Database engine & credentials & remote TLS
    db_client = env.get("DB_CLIENT", "sqlite").strip().lower()
    if db_client != "pg":
        add("JOP-002", "MEDIUM", "DB_CLIENT",
            f"DB_CLIENT is '{db_client}'; SQLite is not recommended for multi-user production Joplin Server.",
            "Use DB_CLIENT=pg with PostgreSQL.")
    else:
        pg_pw = env.get("POSTGRES_PASSWORD", "")
        if pg_pw.strip().lower() in WEAK_PASS or len(pg_pw.strip()) < 12:
            add("JOP-003", "CRITICAL", "POSTGRES_PASSWORD",
                "PostgreSQL password is default ('joplin'), empty, or shorter than 12 characters.",
                "Use a random >= 16-character POSTGRES_PASSWORD.")
        pg_host = env.get("POSTGRES_HOST", "localhost")
        pg_ssl = env.get("PGSSLMODE", "").strip().lower()
        if not is_local_db_host(pg_host) and pg_ssl in ("", "disable", "allow", "prefer"):
            add("JOP-004", "HIGH", "PGSSLMODE",
                f"Remote PostgreSQL host '{pg_host}' has PGSSLMODE='{pg_ssl or 'unset'}' (TLS not enforced).",
                "Set PGSSLMODE=require or verify-full for remote PostgreSQL connections.")

    # 3. Open signup check
    if as_bool(env.get("SIGNUP_ENABLED"), False):
        add("JOP-005", "HIGH", "SIGNUP_ENABLED",
            "Public account self-registration is enabled.",
            "Set SIGNUP_ENABLED=0 unless intentionally running a public instance.")

    # 4. Replay / clock drift protection
    drift_raw = env.get("MAX_TIME_DRIFT")
    if drift_raw is not None and drift_raw.strip() != "":
        try:
            drift = int(drift_raw.strip())
            if drift <= 0 or drift > 60000:
                add("JOP-006", "MEDIUM", "MAX_TIME_DRIFT",
                    f"MAX_TIME_DRIFT={drift} disables or overly widens clock-drift enforcement.",
                    "Keep MAX_TIME_DRIFT at default (5000 ms) or <= 15000 ms with NTP synced.")
        except ValueError:
            add("JOP-006", "MEDIUM", "MAX_TIME_DRIFT",
                f"Invalid integer for MAX_TIME_DRIFT: '{drift_raw}'.",
                "Set MAX_TIME_DRIFT to an integer in milliseconds.")

    # 5. Mailer TLS & credentials
    if as_bool(env.get("MAILER_ENABLED"), False):
        msec = env.get("MAILER_SECURITY", "").strip().lower()
        if msec not in ("starttls", "tls"):
            add("JOP-007", "HIGH", "MAILER_SECURITY",
                f"Mailer is enabled with insecure transport MAILER_SECURITY='{msec or 'unset'}'.",
                "Set MAILER_SECURITY=starttls or tls.")
        mpw = env.get("MAILER_AUTH_PASSWORD", "")
        if mpw.strip().lower() in WEAK_PASS or len(mpw.strip()) < 10:
            add("JOP-008", "MEDIUM", "MAILER_AUTH_PASSWORD",
                "SMTP authentication password is weak or missing.",
                "Use a dedicated app password or API token for MAILER_AUTH_PASSWORD.")

    # 6. Storage driver S3 credentials hygiene
    storage = env.get("STORAGE_DRIVER", "")
    if re.search(r"\bs3\b", storage, re.IGNORECASE) and re.search(r"SecretAccessKey=", storage, re.IGNORECASE):
        m = re.search(r"SecretAccessKey=([^;\s]+)", storage, re.IGNORECASE)
        if m and (m.group(1).lower() in WEAK_PASS or len(m.group(1)) < 16):
            add("JOP-009", "CRITICAL", "STORAGE_DRIVER",
                "S3 SecretAccessKey in STORAGE_DRIVER is weak or placeholder.",
                "Rotate S3 credentials and use an IAM role or >= 24-char secret key.")

    # 7. Running as root / debug mode
    if env.get("APP_LOG_LEVEL", "").strip().lower() == "debug":
        add("JOP-010", "LOW", "APP_LOG_LEVEL",
            "APP_LOG_LEVEL=debug may log sensitive sync metadata.",
            "Use APP_LOG_LEVEL=info or warn in production.")

    penalty = sum(SEV_WEIGHT.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - penalty)
    return {
        "tool": "joplin-server-env-notes-sec-auditor",
        "score": score,
        "status": "PASS" if score >= 80 and not any(f["severity"] == "CRITICAL" for f in findings) else "FAIL",
        "finding_count": len(findings),
        "findings": findings,
    }

def self_test() -> None:
    bad = """
    APP_BASE_URL=http://notes.example.com
    DB_CLIENT=pg
    POSTGRES_HOST=10.20.30.40
    POSTGRES_PASSWORD=joplin
    SIGNUP_ENABLED=1
    MAX_TIME_DRIFT=0
    MAILER_ENABLED=true
    MAILER_SECURITY=none
    MAILER_AUTH_PASSWORD=secret
    STORAGE_DRIVER="Type=S3; Bucket=notes; SecretAccessKey=changeme"
    APP_LOG_LEVEL=debug
    """
    rb = audit_env(parse_dotenv(bad))
    rules = {f["rule"] for f in rb["findings"]}
    for must in ("JOP-001", "JOP-003", "JOP-004", "JOP-005", "JOP-006", "JOP-007", "JOP-008", "JOP-009", "JOP-010"):
        assert must in rules, f"Missing {must}: {rules}"
    assert rb["status"] == "FAIL"

    good = """
    APP_BASE_URL="https://notes.example.com"
    DB_CLIENT=pg
    POSTGRES_HOST=db.internal.example.com
    POSTGRES_PASSWORD="StrongPgPassword!2026#Secure"
    PGSSLMODE=verify-full
    SIGNUP_ENABLED=0
    MAX_TIME_DRIFT=5000
    MAILER_ENABLED=1
    MAILER_SECURITY=tls
    MAILER_AUTH_PASSWORD="smtp_app_token_99887766"
    APP_LOG_LEVEL=info
    """
    rg = audit_env(parse_dotenv(good))
    assert rg["finding_count"] == 0 and rg["score"] == 100 and rg["status"] == "PASS", rg
    print(f"JOPLIN SELF-TEST PASS: bad_findings={rb['finding_count']} bad_score={rb['score']} ok_score={rg['score']}")

def main() -> None:
    ap = argparse.ArgumentParser(description="Audit Joplin Server .env security configuration")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.env_file:
        ap.error("Provide env_file or --self-test")
    res = audit_env(parse_dotenv(Path(args.env_file).read_text(encoding="utf-8")))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["status"] == "PASS" else 1)

if __name__ == "__main__":
    main()
