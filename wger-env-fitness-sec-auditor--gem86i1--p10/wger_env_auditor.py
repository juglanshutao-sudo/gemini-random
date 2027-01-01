#!/usr/bin/env python3
"""Offline wger (self-hosted fitness & nutrition manager) .env security auditor."""
import argparse, ipaddress, json, re, sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_VALS = {"", "changeme", "secret", "wger", "password", "admin", "123456", "django-insecure"}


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


def _is_loopback_host(host) -> bool:
    if not host:
        return False
    h = host.strip("[]").lower()
    if h == "localhost":
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


def _is_plaintext_nonlocal_url(url: str) -> bool:
    try:
        p = urlparse(url.strip())
    except ValueError:
        return False
    return (p.scheme or "").lower() == "http" and not _is_loopback_host(p.hostname)


def audit_env(text: str):
    env = parse_env(text)
    findings = []

    def add(rule, sev, key, msg):
        line = env[key][1] if key in env else 0
        findings.append({"rule": rule, "severity": sev, "key": key, "line": line, "message": msg})

    # 1. SECRET_KEY
    sk = env.get("SECRET_KEY", ("", 0))[0]
    if not sk or len(sk) < 32 or any(w in sk.lower() for w in ("changeme", "wger", "secret", "django-insecure")):
        add("WGER-001", "CRITICAL", "SECRET_KEY", "SECRET_KEY is missing, short (<32 chars), or uses a default placeholder.")

    # 2. SIGNING_KEY (JWT)
    jwtk = env.get("SIGNING_KEY", ("", 0))[0]
    if not jwtk or len(jwtk) < 32 or jwtk == sk:
        add("WGER-002", "HIGH", "SIGNING_KEY", "SIGNING_KEY should be a distinct >=32-char secret separate from SECRET_KEY.")

    # 3. DJANGO_DEBUG
    if env.get("DJANGO_DEBUG", ("False", 0))[0].lower() in ("true", "1", "yes"):
        add("WGER-003", "CRITICAL", "DJANGO_DEBUG", "DJANGO_DEBUG=True exposes internal stack traces and user health/fitness data.")

    # 4. DB password
    dbp = env.get("DJANGO_DB_PASSWORD", ("", 0))[0]
    if dbp.lower() in WEAK_VALS or len(dbp) < 12:
        add("WGER-004", "CRITICAL", "DJANGO_DB_PASSWORD", "DJANGO_DB_PASSWORD is weak, default ('wger'), or <12 chars.")

    # 5. CSRF_TRUSTED_ORIGINS using http:// on non-loopback origin (checked per origin)
    csrf = env.get("CSRF_TRUSTED_ORIGINS", ("", 0))[0]
    bad_origins = [tok for tok in re.split(r"[\s,]+", csrf) if tok and _is_plaintext_nonlocal_url(tok)]
    if bad_origins:
        add("WGER-005", "HIGH", "CSRF_TRUSTED_ORIGINS",
            f"CSRF_TRUSTED_ORIGINS trusts non-TLS http:// origin(s): {', '.join(bad_origins)}.")

    # 6. Open registration & guest users
    reg = env.get("ALLOW_REGISTRATION", ("True", 0))[0].lower()
    guest_users = env.get("ALLOW_GUEST_USERS", ("False", 0))[0].lower()
    if reg in ("true", "1", "yes"):
        add("WGER-006", "MEDIUM", "ALLOW_REGISTRATION", "ALLOW_REGISTRATION=True allows public account creation on personal instance; disable after setup.")
    if guest_users in ("true", "1", "yes"):
        add("WGER-007", "LOW", "ALLOW_GUEST_USERS", "ALLOW_GUEST_USERS=True allows anonymous guest accounts; disable for private deployments.")

    # 7. Site URL plaintext
    surl = env.get("SITE_URL", ("", 0))[0]
    if surl and _is_plaintext_nonlocal_url(surl):
        add("WGER-008", "HIGH", "SITE_URL", f"SITE_URL={surl} uses plaintext HTTP.")

    # 8. SSL redirect disabled
    if env.get("DJANGO_SECURE_SSL_REDIRECT", ("True", 0))[0].lower() in ("false", "0", "no"):
        add("WGER-009", "MEDIUM", "DJANGO_SECURE_SSL_REDIRECT", "DJANGO_SECURE_SSL_REDIRECT=False disables HTTPS enforcement.")

    score = max(0, 100 - sum({"CRITICAL": 30, "HIGH": 18, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    bad = """
SECRET_KEY=wger-insecure-key
SIGNING_KEY=wger-insecure-key
DJANGO_DEBUG=True # debug mode
DJANGO_DB_PASSWORD=wger
CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://fit.example.org
ALLOW_REGISTRATION=True
ALLOW_GUEST_USERS=True
SITE_URL=HTTP://fit.example.org
DJANGO_SECURE_SSL_REDIRECT=False
"""
    rb = audit_env(bad)
    rules = {f["rule"] for f in rb["findings"]}
    expected = {"WGER-001", "WGER-002", "WGER-003", "WGER-004", "WGER-005", "WGER-006", "WGER-007", "WGER-008", "WGER-009"}
    assert expected.issubset(rules), f"Missing rules: {expected - rules}"

    good = """
SECRET_KEY=a1b2c3d4e5f60718293a4b5c6d7e8f901234567890abcdef
SIGNING_KEY=ffeeddccbbaa998877665544332211009988776655443322
DJANGO_DEBUG=False
DJANGO_DB_PASSWORD=Qp9!xL4#vN2mK8wZ
CSRF_TRUSTED_ORIGINS=https://fit.example.org,http://[::1]:8000
ALLOW_REGISTRATION=False
ALLOW_GUEST_USERS=False
SITE_URL=https://fit.example.org
DJANGO_SECURE_SSL_REDIRECT=True
"""
    rg = audit_env(good)
    assert rg["total_findings"] == 0 and rg["score"] == 100, f"Unexpected findings: {rg}"
    print(f"WGER_AUDIT_SELFTEST_PASS bad_findings={rb['total_findings']} bad_score={rb['score']} good_score={rg['score']}")


def main():
    ap = argparse.ArgumentParser(description="wger .env security auditor")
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
