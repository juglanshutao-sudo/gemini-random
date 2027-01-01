#!/usr/bin/env python3
"""Offline Funkwhale (Fediverse ActivityPub audio server) .env security auditor."""
import argparse, ipaddress, json, re, sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PLACEHOLDERS = {"changeme", "change-me", "secret", "django-insecure", "password", "funkwhale", "example.com", "your-domain.tld", "postgres", "123456"}


def _strip_unquoted_comment(val: str) -> str:
    if not val:
        return val
    if val[0] in ("'", '"'):
        q = val[0]
        i = 1
        while i < len(val):
            if val[i] == "\\" and q == '"' and i + 1 < len(val):
                i += 2
                continue
            if val[i] == q:
                return val[1:i]
            i += 1
        return val[1:]
    for idx, ch in enumerate(val):
        if ch == "#" and (idx == 0 or val[idx - 1].isspace()):
            return val[:idx].strip()
    return val.strip()


def parse_env(text: str):
    env = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = _strip_unquoted_comment(v.strip())
        env[k] = (v, lineno)
    return env


def _is_local_host(host) -> bool:
    if not host:
        return False
    h = host.strip("[]").lower()
    if h in ("localhost", "127.0.0.1", "::1", "redis", "postgres", "db"):
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


def audit_env(text: str):
    env = parse_env(text)
    findings = []

    def add(rule, sev, key, msg):
        line = env[key][1] if key in env else 0
        findings.append({"rule": rule, "severity": sev, "key": key, "line": line, "message": msg})

    sk = env.get("DJANGO_SECRET_KEY", ("", 0))[0]
    if not sk:
        add("FW-001", "CRITICAL", "DJANGO_SECRET_KEY", "DJANGO_SECRET_KEY is missing.")
    elif len(sk) < 32 or any(p in sk.lower() for p in PLACEHOLDERS):
        add("FW-002", "CRITICAL", "DJANGO_SECRET_KEY", "DJANGO_SECRET_KEY is weak, short (<32 chars), or uses a placeholder.")

    if env.get("DEBUG", ("false", 0))[0].lower() in ("true", "1", "yes"):
        add("FW-003", "CRITICAL", "DEBUG", "DEBUG=True leaks stack traces, settings, and secrets in production.")

    proto = env.get("FUNKWHALE_PROTOCOL", ("https", 0))[0].lower()
    if proto != "https":
        add("FW-004", "HIGH", "FUNKWHALE_PROTOCOL", f"FUNKWHALE_PROTOCOL={proto} breaks ActivityPub federation security; require https.")

    host = env.get("FUNKWHALE_HOSTNAME", ("", 0))[0].lower()
    if not host or host in ("localhost", "127.0.0.1", "yourdomain.funkwhale"):
        add("FW-005", "HIGH", "FUNKWHALE_HOSTNAME", f"FUNKWHALE_HOSTNAME={host or '<empty>'} is not a valid public FQDN.")

    bind = env.get("FUNKWHALE_API_IP", ("127.0.0.1", 0))[0]
    if bind in ("0.0.0.0", "::", "*"):
        add("FW-006", "HIGH", "FUNKWHALE_API_IP", f"FUNKWHALE_API_IP={bind} exposes Django API directly; bind 127.0.0.1 behind reverse proxy.")

    if env.get("REVERSE_PROXY_TYPE", ("", 0))[0] and env.get("SECURE_PROXY_SSL_HEADER", ("", 0))[0] == "":
        add("FW-007", "MEDIUM", "SECURE_PROXY_SSL_HEADER", "REVERSE_PROXY_TYPE set without SECURE_PROXY_SSL_HEADER check.")

    db = env.get("DATABASE_URL", ("", 0))[0]
    if db:
        try:
            pdb = urlparse(db)
            scheme = (pdb.scheme or "").lower()
            if scheme.startswith("sqlite"):
                add("FW-008", "HIGH", "DATABASE_URL", "SQLite DATABASE_URL is unsupported for production Funkwhale; use PostgreSQL.")
            else:
                db_pw = pdb.password or ""
                if not db_pw or db_pw.lower() in PLACEHOLDERS or len(db_pw) < 10:
                    add("FW-009", "CRITICAL", "DATABASE_URL", "DATABASE_URL has missing, short (<10 chars), or weak/default password.")
                qs = parse_qs(pdb.query or "")
                sslmode = (qs.get("sslmode", [""])[0]).lower()
                if pdb.hostname and not _is_local_host(pdb.hostname) and sslmode not in ("require", "verify-ca", "verify-full"):
                    add("FW-012", "MEDIUM", "DATABASE_URL", f"Remote DATABASE_URL ({pdb.hostname}) lacks sslmode=require/verify-full.")
        except ValueError:
            add("FW-009", "HIGH", "DATABASE_URL", "DATABASE_URL is malformed and could not be parsed.")

    cache = env.get("CACHE_URL", ("", 0))[0]
    if cache.startswith(("redis://", "rediss://")):
        try:
            parsed = urlparse(cache)
            pw = parsed.password or ""
            if not pw and not _is_local_host(parsed.hostname):
                add("FW-010", "MEDIUM", "CACHE_URL", f"Remote Redis CACHE_URL ({parsed.hostname}) lacks authentication credentials.")
            elif pw and pw.lower() in PLACEHOLDERS:
                add("FW-010", "HIGH", "CACHE_URL", "CACHE_URL Redis password uses a weak/default placeholder.")
        except ValueError:
            add("FW-010", "MEDIUM", "CACHE_URL", "CACHE_URL is malformed and could not be parsed.")

    ah = env.get("DJANGO_ALLOWED_HOSTS", ("", 0))[0]
    if "*" in ah:
        add("FW-011", "HIGH", "DJANGO_ALLOWED_HOSTS", "DJANGO_ALLOWED_HOSTS contains wildcard '*', enabling HTTP Host header attacks.")

    score = max(0, 100 - sum({"CRITICAL": 30, "HIGH": 18, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    bad = """
export DJANGO_SECRET_KEY=django-insecure-short # comment
DEBUG=True
FUNKWHALE_PROTOCOL=http
FUNKWHALE_HOSTNAME=localhost
FUNKWHALE_API_IP=0.0.0.0
DATABASE_URL=postgresql://funkwhale:password@db.remote.org:5432/funkwhale
CACHE_URL=redis://10.0.0.5:6379/0
DJANGO_ALLOWED_HOSTS=*
"""
    rb = audit_env(bad)
    rules = {f["rule"] for f in rb["findings"]}
    expected = {"FW-002", "FW-003", "FW-004", "FW-005", "FW-006", "FW-009", "FW-010", "FW-011", "FW-012"}
    assert expected.issubset(rules), f"Missing rules: {expected - rules}"

    # Verify malformed URL does not crash
    mal = "DJANGO_SECRET_KEY=9f8e7d6c5b4a3210fedcba9876543210abcdef9a7b5c3d1e\nCACHE_URL=redis://[::1:6379/0\n"
    rm = audit_env(mal)
    assert any(f["rule"] == "FW-010" for f in rm["findings"])

    good = """
DJANGO_SECRET_KEY=9f8e7d6c5b4a3210fedcba9876543210abcdef9a7b5c3d1e
DEBUG=False
FUNKWHALE_PROTOCOL=https
FUNKWHALE_HOSTNAME=audio.example.org
FUNKWHALE_API_IP=127.0.0.1
DATABASE_URL=postgresql://fw_user:Xy9$kL2!pQ7m@127.0.0.1:5432/funkwhale
CACHE_URL=redis://:Str0ngR3d1sP@ss!@127.0.0.1:6379/0
DJANGO_ALLOWED_HOSTS=audio.example.org
"""
    rg = audit_env(good)
    assert rg["total_findings"] == 0 and rg["score"] == 100, f"Unexpected findings: {rg}"
    print(f"FUNKWHALE_AUDIT_SELFTEST_PASS bad_findings={rb['total_findings']} bad_score={rb['score']} good_score={rg['score']}")


def main():
    ap = argparse.ArgumentParser(description="Funkwhale .env security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Specify an .env file or --self-test")
    res = audit_env(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Score: {res['score']}/100 ({res['total_findings']} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule']} (line {f['line']}) {f['key']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
