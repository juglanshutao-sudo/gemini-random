import argparse, json, sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

WEAK = {"", "secret", "changeme", "nextauth_secret", "calendsock", "password"}

def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
            v = v[1:-1]
        else:
            # Strip unquoted inline comments preceded by whitespace
            for i, ch in enumerate(v):
                if ch == "#" and (i == 0 or v[i - 1].isspace()):
                    v = v[:i].rstrip()
                    break
        env[k.strip()] = v
    return env

def is_insecure_http_url(url: str) -> bool:
    if not url:
        return False
    try:
        u = urlparse(url)
    except ValueError:
        return False
    if (u.scheme or "").lower() != "http":
        return False
    host = (u.hostname or "").lower()
    return host not in ("localhost", "127.0.0.1", "::1")

def audit(env: dict) -> list:
    findings = []
    def add(rule, sev, key, msg):
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg})

    for sk, rule in [("NEXTAUTH_SECRET", "CC-001"), ("CALENDSO_ENCRYPTION_KEY", "CC-002")]:
        v = env.get(sk, "")
        if not v or v.lower() in WEAK or len(v) < 32 or len(set(v)) < 10:
            add(rule, "CRITICAL", sk, f"{sk} is missing, default, or low-entropy (<32 chars / <10 unique).")

    for uk, rule in [("NEXT_PUBLIC_WEBAPP_URL", "CC-003"), ("NEXTAUTH_URL", "CC-004")]:
        if is_insecure_http_url(env.get(uk, "")):
            add(rule, "HIGH", uk, f"{uk} uses plaintext HTTP on non-loopback host.")

    db = env.get("DATABASE_URL", "")
    if db:
        try:
            u = urlparse(db)
            sslmode = (parse_qs(u.query).get("sslmode", [""])[0] or "").lower()
            if sslmode in ("disable", "allow", "prefer", ""):
                add("CC-005", "HIGH", "DATABASE_URL", "DATABASE_URL lacks strong sslmode=require/verify-full.")
            pw = u.password or ""
            if not pw or pw.lower() in WEAK or len(pw) < 12 or len(set(pw)) < 8:
                add("CC-006", "CRITICAL", "DATABASE_URL", "DATABASE_URL password is weak, low-entropy, or missing.")
        except ValueError:
            add("CC-005", "HIGH", "DATABASE_URL", "DATABASE_URL is malformed and could not be parsed.")

    if env.get("NEXT_PUBLIC_DISABLE_SIGNUP", "false").lower() in ("false", "0", "no"):
        add("CC-007", "MEDIUM", "NEXT_PUBLIC_DISABLE_SIGNUP", "Public signup is enabled; verify this is intentional for self-hosted deployments.")

    return findings

def run_self_test():
    vuln = '''
export NEXTAUTH_SECRET=nextauth_secret
CALENDSO_ENCRYPTION_KEY=11111111111111111111111111111111
NEXT_PUBLIC_WEBAPP_URL=http://localhost.evil.com
NEXTAUTH_URL=HTTP://cal.example.com/api/auth
DATABASE_URL=postgresql://cal:aaaaaaaaaaaa@db:5432/cal?sslmode=disable # inline
NEXT_PUBLIC_DISABLE_SIGNUP=false
'''
    f_v = audit(parse_env(vuln))
    assert {x["rule"] for x in f_v} == {f"CC-00{i}" for i in range(1, 8)}, f"Got {f_v}"
    hard = '''
NEXTAUTH_SECRET=9xK2mP7qW4zR1vL8nB5cF0yH3jD6sA8eU2gV9iO4
CALENDSO_ENCRYPTION_KEY=T4wQ9zX2mK7pR1vL8nB5cF0yH3jD6sA8eU2gV9iO
NEXT_PUBLIC_WEBAPP_URL=https://cal.example.com
NEXTAUTH_URL=https://cal.example.com/api/auth
DATABASE_URL=postgresql://cal:M8!xK2pQ9zL4wR7v@db.internal:5432/cal?sslmode=verify-full # ok
NEXT_PUBLIC_DISABLE_SIGNUP=true
'''
    assert len(audit(parse_env(hard))) == 0
    print(f"[PASS] Cal.com V3 auditor self-test: vuln={len(f_v)} findings, bypass/entropy/comment checks OK, hardened=0")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Cal.com .env Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    elif args.file:
        print(json.dumps(audit(parse_env(Path(args.file).read_text(encoding="utf-8"))), indent=2, ensure_ascii=False))
    else:
        ap.print_help(); sys.exit(1)
