import argparse, ipaddress, json, sys
from pathlib import Path
from urllib.parse import urlparse

WEAK_PW = {"", "password", "ghost", "secret", "root", "changeme", "123456"}

def is_insecure_http_url(url: str) -> bool:
    if not url:
        return False
    try:
        u = urlparse(url)
    except ValueError:
        return False
    return (u.scheme or "").lower() == "http" and (u.hostname or "").lower() not in ("localhost", "127.0.0.1", "::1")

def audit(cfg: dict) -> list:
    if not isinstance(cfg, dict):
        return [{"rule": "GH-000", "severity": "HIGH", "path": "$", "message": "Root JSON must be an object."}]
    findings = []
    def add(rule, sev, path, msg):
        findings.append({"rule": rule, "severity": sev, "path": path, "message": msg})

    if is_insecure_http_url(str(cfg.get("url", ""))):
        add("GH-001", "HIGH", "url", "Ghost site url uses plaintext HTTP on non-loopback host.")

    srv = cfg.get("server") if isinstance(cfg.get("server"), dict) else {}
    host = str(srv.get("host", "")).strip()
    if host:
        try:
            if ipaddress.ip_address(host).is_unspecified:
                add("GH-002", "HIGH", "server.host", f"Ghost binds directly to unspecified address {host}; bind 127.0.0.1 behind reverse proxy.")
        except ValueError:
            pass

    db = cfg.get("database") if isinstance(cfg.get("database"), dict) else {}
    conn = db.get("connection") if isinstance(db.get("connection"), dict) else {}
    if db.get("client") in ("mysql", "mysql2", "pg"):
        pw = str(conn.get("password", ""))
        if pw.lower() in WEAK_PW or len(pw) < 12 or len(set(pw)) < 8:
            add("GH-003", "CRITICAL", "database.connection.password", "Database password is weak or low-entropy.")
        ssl = conn.get("ssl")
        ssl_bad = (
            not ssl
            or (isinstance(ssl, str) and ssl.strip().lower() in ("false", "0", "off", "disable"))
            or (isinstance(ssl, dict) and ssl.get("rejectUnauthorized") is False)
        )
        if ssl_bad:
            add("GH-004", "MEDIUM", "database.connection.ssl", "Database TLS/SSL is disabled or rejectUnauthorized=false.")

    mail = cfg.get("mail") if isinstance(cfg.get("mail"), dict) else {}
    mail_opts = mail.get("options") if isinstance(mail.get("options"), dict) else {}
    if mail_opts and mail_opts.get("secure") is False:
        add("GH-005", "MEDIUM", "mail.options.secure", "SMTP transport has secure=false.")

    sec = cfg.get("security") if isinstance(cfg.get("security"), dict) else {}
    if sec.get("staffDeviceVerification") is False:
        add("GH-006", "HIGH", "security.staffDeviceVerification", "Staff device verification (2FA email check) is disabled.")

    spam = cfg.get("spam") if isinstance(cfg.get("spam"), dict) else {}
    ulog = spam.get("user_login") if isinstance(spam.get("user_login"), dict) else {}
    fr = ulog.get("freeRetries", 5)
    if isinstance(fr, (int, float)) and not isinstance(fr, bool) and fr > 20:
        add("GH-007", "MEDIUM", "spam.user_login.freeRetries", "Login brute-force freeRetries threshold is excessively high (>20).")

    return findings

def run_self_test():
    vuln = {
        "url": "HTTP://localhost.evil.com",
        "server": {"host": "0:0:0:0:0:0:0:0", "port": 2368},
        "database": {"client": "mysql2", "connection": {"host": "db", "user": "ghost", "password": "ghost", "ssl": {"rejectUnauthorized": False}}},
        "mail": {"transport": "SMTP", "options": {"host": "smtp.example.com", "secure": False}},
        "security": {"staffDeviceVerification": False},
        "spam": {"user_login": {"freeRetries": 100}},
    }
    f_v = audit(vuln)
    assert {x["rule"] for x in f_v} == {f"GH-00{i}" for i in range(1, 8)}, f"Got {f_v}"
    # Non-dict resilience & IPv6 loopback no false positive
    assert len(audit({"url": "http://[::1]:2368", "server": None, "spam": {"user_login": {"freeRetries": "100"}}})) == 0
    hard = {
        "url": "https://blog.example.com",
        "server": {"host": "127.0.0.1", "port": 2368},
        "database": {"client": "mysql2", "connection": {"host": "db.internal", "user": "ghost", "password": "X9!kP2mQ8zL4wR1v", "ssl": {"rejectUnauthorized": True}}},
        "mail": {"transport": "SMTP", "options": {"host": "smtp.example.com", "secure": True}},
        "security": {"staffDeviceVerification": True},
        "spam": {"user_login": {"freeRetries": 5}},
    }
    assert len(audit(hard)) == 0
    print(f"[PASS] Ghost V3 config auditor self-test: vuln={len(f_v)} findings, SSL/IPv6/non-dict checks OK, hardened=0")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Ghost config.production.json Security Auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    elif args.file:
        print(json.dumps(audit(json.loads(Path(args.file).read_text(encoding="utf-8"))), indent=2, ensure_ascii=False))
    else:
        ap.print_help(); sys.exit(1)
