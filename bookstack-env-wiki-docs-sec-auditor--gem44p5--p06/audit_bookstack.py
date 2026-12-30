import argparse, base64, binascii, json, sys
from pathlib import Path
from urllib.parse import urlparse

WEAK = {"", "secret", "password", "bookstack", "changeme", "some_random_string", "base64:aaaa"}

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

    if env.get("APP_DEBUG", "false").lower() in ("true", "1", "yes"):
        add("BS-001", "CRITICAL", "APP_DEBUG", "Laravel APP_DEBUG=true leaks stack traces and environment secrets.")

    key = env.get("APP_KEY", "")
    key_bad = False
    if not key or key.lower() in WEAK:
        key_bad = True
    elif key.startswith("base64:"):
        raw_k = key[7:]
        try:
            decoded = base64.b64decode(raw_k, validate=True)
            if len(decoded) < 32 or len(set(decoded)) < 10:
                key_bad = True
        except (binascii.Error, ValueError):
            key_bad = True
    else:
        if len(key) < 32 or len(set(key)) < 10:
            key_bad = True
    if key_bad:
        add("BS-002", "CRITICAL", "APP_KEY", "APP_KEY is missing, invalid base64, short (<32 bytes), or low-entropy.")

    if is_insecure_http_url(env.get("APP_URL", "")):
        add("BS-003", "HIGH", "APP_URL", "APP_URL uses plaintext HTTP on non-loopback host.")

    dbp = env.get("DB_PASS", "")
    if dbp.lower() in WEAK or len(dbp) < 12 or len(set(dbp)) < 8:
        add("BS-004", "HIGH", "DB_PASS", "Database password is weak or shorter than 12 characters.")

    if env.get("SESSION_SECURE_COOKIE", "true").lower() in ("false", "0", "no"):
        add("BS-005", "HIGH", "SESSION_SECURE_COOKIE", "SESSION_SECURE_COOKIE=false permits session cookies over HTTP.")

    if env.get("ALLOW_CONTENT_SCRIPTS", "false").lower() in ("true", "1", "yes"):
        add("BS-006", "CRITICAL", "ALLOW_CONTENT_SCRIPTS", "ALLOW_CONTENT_SCRIPTS=true enables stored XSS via wiki pages.")

    if "*" in env.get("ALLOWED_IFRAME_HOSTS", "").replace(",", " ").split():
        add("BS-007", "MEDIUM", "ALLOWED_IFRAME_HOSTS", "Wildcard '*' in ALLOWED_IFRAME_HOSTS weakens CSP frame-src.")

    return findings

def run_self_test():
    vuln = '''
export APP_DEBUG=true # prod comment
APP_KEY=base64:NOT_VALID_BASE64_!@#$%^&*()_1234567890
APP_URL=http://localhost.evil.com
DB_PASS=bookstack
SESSION_SECURE_COOKIE=false
ALLOW_CONTENT_SCRIPTS=true
ALLOWED_IFRAME_HOSTS=https://a.com *
'''
    f_v = audit(parse_env(vuln))
    assert {x["rule"] for x in f_v} == {f"BS-00{i}" for i in range(1, 8)}, f"Got {f_v}"
    assert not any(x["rule"] == "BS-003" for x in audit(parse_env("APP_URL=http://[::1]:8080\n")))
    valid_key = "base64:" + base64.b64encode(bytes(range(32))).decode("ascii")
    hard = f'''
APP_DEBUG=false
APP_KEY={valid_key}
APP_URL=https://wiki.corp.example
DB_PASS=X8#mK2pQ9zL4wR7vN1!
SESSION_SECURE_COOKIE=true
ALLOW_CONTENT_SCRIPTS=false
ALLOWED_IFRAME_HOSTS=https://www.youtube.com
'''
    assert len(audit(parse_env(hard))) == 0
    print(f"[PASS] BookStack V3 auditor self-test: vuln={len(f_v)} findings, base64/bypass/wildcard checks OK, hardened=0")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="BookStack .env Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    elif args.file:
        print(json.dumps(audit(parse_env(Path(args.file).read_text(encoding="utf-8"))), indent=2, ensure_ascii=False))
    else:
        ap.print_help(); sys.exit(1)
