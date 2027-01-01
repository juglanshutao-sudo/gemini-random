#!/usr/bin/env python3
"""
P10: Wakapi Self-Hosted Coding Stats (config.yml) Security Auditor
Batch: 20270101-gem-87j2 (gem87j2)
"""
import argparse, json, sys
from pathlib import Path
from urllib.parse import urlparse
import yaml

WEAK_SECRETS = {"", "changeme", "secret", "wakapi", "password", "123456"}
LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def _is_true(v) -> bool:
    return v is True or str(v).strip().lower() in {'true', 'yes', '1', 'on'}


def audit_config(cfg: dict) -> list:
    if not isinstance(cfg, dict):
        raise ValueError("YAML root must be a mapping")
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    sec = cfg.get("security") if isinstance(cfg.get("security"), dict) else {}
    srv = cfg.get("server") if isinstance(cfg.get("server"), dict) else {}
    db = cfg.get("db") if isinstance(cfg.get("db"), dict) else {}

    salt = str(sec.get("password_salt", "")).strip()
    if salt.lower() in WEAK_SECRETS or len(salt) < 24 or salt.isdigit() or len(set(salt)) < 6:
        add("WKP-WEAK-SALT", "CRITICAL", f"security.password_salt is missing, default, or < 24 chars (len={len(salt)}).",
            "Generate a >= 32-char CSPRNG salt (`openssl rand -hex 32`).")

    if _is_true(sec.get("insecure_cookies", False)):
        add("WKP-INSECURE-COOKIES", "HIGH", "security.insecure_cookies=true sends session cookies over plaintext HTTP.",
            "Set security.insecure_cookies: false behind HTTPS.")

    if _is_true(sec.get("allow_signup", False)):
        add("WKP-OPEN-SIGNUP", "HIGH", "security.allow_signup=true allows unauthenticated public registration.",
            "Set security.allow_signup: false for personal/team Wakapi instances.")

    if _is_true(sec.get("expose_metrics", False)):
        add("WKP-EXPOSED-METRICS", "MEDIUM", "security.expose_metrics=true exposes Prometheus /api/metrics endpoint.",
            "Disable expose_metrics unless restricted to an internal network.")

    pub_url = str(srv.get("public_url", "")).strip()
    if pub_url:
        u = urlparse(pub_url)
        if u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK:
            add("WKP-HTTP-PUBLIC-URL", "HIGH", f"server.public_url uses plaintext HTTP ('{pub_url}').",
                "Serve Wakapi over HTTPS and set server.public_url to https://...")

    dialect = str(db.get("dialect", "sqlite3")).lower()
    if "sqlite" not in dialect:
        pw = str(db.get("password", "")).strip()
        if pw.lower() in WEAK_SECRETS or len(pw) < 12:
            add("WKP-WEAK-DB-PASS", "CRITICAL", f"Non-SQLite db.password ({dialect}) is weak or < 12 chars.",
                "Use a >= 16-char random database password.")

    if str(cfg.get("env", "production")).lower() != "production":
        add("WKP-DEV-ENV", "MEDIUM", f"env='{cfg.get('env')}' enables development diagnostics/logging.",
            "Set env: production.")
    return findings


def self_test() -> int:
    insecure = """
env: dev
server:
  public_url: http://waka.example.com
security:
  password_salt: changeme
  insecure_cookies: true
  allow_signup: true
  expose_metrics: true
db:
  dialect: postgres
  password: password
"""
    hardened = """
env: production
server:
  public_url: https://waka.example.com
security:
  password_salt: 9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d
  insecure_cookies: false
  allow_signup: false
  expose_metrics: false
db:
  dialect: postgres
  password: K9xR4mQ7vL2pZ8wN5yB3
"""
    fb = audit_config(yaml.safe_load(insecure))
    fg = audit_config(yaml.safe_load(hardened))
    assert len(fb) == 7, f"Expected 7, got {len(fb)}: {[x['id'] for x in fb]}"
    assert len(fg) == 0, f"Expected 0, got {len(fg)}: {[x['id'] for x in fg]}"
    print(f"WAKAPI SELF-TEST PASS: insecure={len(fb)}, hardened={len(fg)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Wakapi config.yml Security Auditor")
    ap.add_argument("yml_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: sys.exit(self_test())
    if not args.yml_file: ap.error("Provide config.yml path or --self-test")
    try:
        cfg = yaml.safe_load(Path(args.yml_file).read_text(encoding="utf-8"))
        findings = audit_config(cfg)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr); sys.exit(2)
    print(json.dumps(findings, indent=2) if args.json else "\n".join(f"[{f['severity']}] {f['id']}: {f['message']}" for f in findings))
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)

if __name__ == "__main__":
    main()
