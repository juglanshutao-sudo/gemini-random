import argparse, ipaddress, json, sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

WEAK_SECRETS = {"", "secret", "password", "admin", "miniflux", "changeme", "123456", "test"}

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

    db = env.get("DATABASE_URL", "")
    if db:
        try:
            u = urlparse(db)
            qs = parse_qs(u.query)
            sslmode = (qs.get("sslmode", [""])[0] or "").lower()
            if sslmode in ("disable", "allow", "prefer", ""):
                add("MF-001", "HIGH", "DATABASE_URL", f"PostgreSQL sslmode is weak or omitted ('{sslmode or 'unset'}'); enforce sslmode=require or verify-full.")
            pw = u.password or ""
            if pw.lower() in WEAK_SECRETS or len(pw) < 12 or len(set(pw)) < 8:
                add("MF-002", "CRITICAL", "DATABASE_URL", "Database password is missing, default, short (<12), or low-entropy.")
        except ValueError:
            add("MF-001", "HIGH", "DATABASE_URL", "DATABASE_URL is malformed and could not be parsed.")

    if is_insecure_http_url(env.get("BASE_URL", "")):
        add("MF-003", "HIGH", "BASE_URL", "BASE_URL uses plaintext HTTP on a non-loopback host.")

    if env.get("DISABLE_HSTS", "0").lower() in ("1", "true", "yes"):
        add("MF-004", "MEDIUM", "DISABLE_HSTS", "HSTS is explicitly disabled.")

    if env.get("CREATE_ADMIN", "0").lower() in ("1", "true", "yes"):
        apw = env.get("ADMIN_PASSWORD", "")
        if apw.lower() in WEAK_SECRETS or len(apw) < 12 or len(set(apw)) < 8:
            add("MF-005", "CRITICAL", "ADMIN_PASSWORD", "CREATE_ADMIN=1 with weak/low-entropy ADMIN_PASSWORD.")

    if env.get("DEBUG", "0").lower() in ("1", "true", "yes"):
        add("MF-006", "MEDIUM", "DEBUG", "DEBUG logging enabled in production may leak request headers/tokens.")

    if env.get("METRICS_COLLECTOR", "0").lower() in ("1", "true", "yes"):
        allowed = env.get("METRICS_ALLOWED_NETWORKS", "")
        nets = [x.strip() for x in allowed.split(",") if x.strip()]
        wildcard = not nets
        for item in nets:
            try:
                net = ipaddress.ip_network(item, strict=False)
                if net.prefixlen <= 1:
                    wildcard = True
            except ValueError:
                wildcard = True
        if wildcard:
            add("MF-007", "HIGH", "METRICS_ALLOWED_NETWORKS", "Prometheus metrics endpoint exposed to wildcard/overly broad network.")

    return findings

def run_self_test():
    vuln = '''
export DATABASE_URL=postgres://miniflux:aaaaaaaaaaaa@db:5432/miniflux?sslmode=disable # inline comment
BASE_URL=HTTP://localhost.evil.com
DISABLE_HSTS=1 # disable
CREATE_ADMIN=1
ADMIN_PASSWORD=aaaaaaaaaaaa
DEBUG=1 # debug mode
METRICS_COLLECTOR=1
METRICS_ALLOWED_NETWORKS=0.0.0.0/1
'''
    f_vuln = audit(parse_env(vuln))
    rules = {x["rule"] for x in f_vuln}
    assert rules == {"MF-001", "MF-002", "MF-003", "MF-004", "MF-005", "MF-006", "MF-007"}, f"Unexpected: {rules}"
    # Verify IPv6 loopback is NOT falsely flagged and malformed IPv6 URL doesn't crash
    assert len(audit(parse_env("BASE_URL=http://[::1]:8080\n"))) == 0
    assert any(x["rule"] == "MF-001" for x in audit(parse_env("DATABASE_URL=postgres://u:StrongPass123!@[::1:5432/d\n")))
    hard = '''
DATABASE_URL=postgres://miniflux:S9x!kP2mQ8zL4wR1@db.internal:5432/miniflux?sslmode=verify-full
BASE_URL=https://rss.example.com
DISABLE_HSTS=0
CREATE_ADMIN=0
DEBUG=0
METRICS_COLLECTOR=1
METRICS_ALLOWED_NETWORKS=127.0.0.1/32
'''
    assert len(audit(parse_env(hard))) == 0
    print(f"[PASS] Miniflux V3 auditor self-test: vuln={len(f_vuln)} findings, IPv6/bypass/comment checks OK, hardened=0")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Miniflux .env Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    elif args.file:
        print(json.dumps(audit(parse_env(Path(args.file).read_text(encoding="utf-8"))), indent=2, ensure_ascii=False))
    else:
        ap.print_help(); sys.exit(1)
