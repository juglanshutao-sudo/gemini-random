#!/usr/bin/env python3
"""LubeLogger .env vehicle maintenance server security auditor."""
import argparse
import json
from urllib.parse import urlparse


def strip_inline_comment(val: str) -> str:
    val = val.strip()
    if not val:
        return ""
    if val[0] in ("'", '"'):
        q = val[0]
        out = []
        esc = False
        for ch in val[1:]:
            if esc:
                out.append(ch)
                esc = False
            elif ch == "\\" and q == '"':
                esc = True
            elif ch == q:
                break
            else:
                out.append(ch)
        return "".join(out)
    for i, ch in enumerate(val):
        if ch == "#" and (i == 0 or val[i - 1].isspace()):
            return val[:i].strip()
    return val


def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export ") or line.startswith("export\t"):
            line = line[6:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if not k:
            continue
        env[k] = strip_inline_comment(v)
    return env


def is_truthy(val: str) -> bool:
    return str(val).strip().lower() in ("1", "true", "yes", "on")


def is_weak_secret(val: str, min_len: int = 16) -> bool:
    v = val.strip()
    if len(v) < min_len:
        return True
    low = v.lower()
    weak_tokens = ("changeme", "password", "secret", "example", "default", "admin", "123456", "lubelogger", "postgres")
    if low in weak_tokens:
        return True
    # Avoid substring false positives on high-entropy >=20-char random secrets
    if len(v) >= 20 and len(set(v)) >= 12:
        return False
    return any(tok in low for tok in weak_tokens)


def parse_pg_conn(conn_str: str) -> dict:
    out = {}
    for part in conn_str.split(";"):
        part = part.strip()
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        norm_k = "".join(k.strip().lower().split())
        out[norm_k] = v.strip()
    return out


def audit_env(text: str) -> dict:
    env = parse_env(text)
    findings = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({"rule_id": rule_id, "severity": severity, "key": key, "message": message, "remediation": remediation})

    # LL001: Authentication disabled or missing root auth
    if not is_truthy(env.get("LUBELOGGER_ENABLE_AUTH", "")):
        add("LL001", "CRITICAL", "LUBELOGGER_ENABLE_AUTH",
            "Authentication is disabled or unset; vehicle records and receipts are exposed without login.",
            "Set LUBELOGGER_ENABLE_AUTH=true and configure a strong root password or OIDC provider.")

    # LL002: Weak or plaintext default root password if present
    if "LUBELOGGER_ROOT_PASSWORD" in env and is_weak_secret(env["LUBELOGGER_ROOT_PASSWORD"], 14):
        add("LL002", "HIGH", "LUBELOGGER_ROOT_PASSWORD",
            "Root password is weak, short (<14 chars), or uses a placeholder token.",
            "Use a randomly generated >=16-character password or prefer OIDC/SSO.")

    # LL003 & LL004: PostgreSQL connection string parsed by key=value segments
    pg = env.get("POSTGRES_CONNECTION", "")
    if pg:
        pg_kv = parse_pg_conn(pg)
        ssl_mode = pg_kv.get("sslmode", "").lower()
        if ssl_mode == "disable":
            add("LL003", "HIGH", "POSTGRES_CONNECTION",
                "PostgreSQL connection explicitly disables TLS (SSL Mode=Disable).",
                "Enable SSL Mode=Require or VerifyFull for non-local database connections.")
        pg_pw = pg_kv.get("password", pg_kv.get("pwd", ""))
        if pg_pw and is_weak_secret(pg_pw, 12):
            add("LL004", "CRITICAL", "POSTGRES_CONNECTION",
                "PostgreSQL connection string contains a default or weak password.",
                "Rotate the database password to a >=20-char random secret.")

    # LL005: Open registration allowed
    if is_truthy(env.get("LUBELOGGER_OPEN_REGISTRATION", "")):
        add("LL005", "HIGH", "LUBELOGGER_OPEN_REGISTRATION",
            "Open user registration is enabled, allowing arbitrary account creation.",
            "Set LUBELOGGER_OPEN_REGISTRATION=false and use invitation tokens.")

    # LL006: Insecure HTTP domain
    domain = env.get("LUBELOGGER_DOMAIN", "")
    if domain:
        try:
            u = urlparse(domain)
            if u.scheme == "http" and u.hostname not in ("localhost", "127.0.0.1", "::1"):
                add("LL006", "MEDIUM", "LUBELOGGER_DOMAIN",
                    f"Public LUBELOGGER_DOMAIN uses plaintext http:// ({u.hostname}).",
                    "Serve LubeLogger behind an HTTPS reverse proxy and set https:// in LUBELOGGER_DOMAIN.")
        except ValueError:
            add("LL006", "MEDIUM", "LUBELOGGER_DOMAIN",
                "LUBELOGGER_DOMAIN could not be parsed as a valid URL.",
                "Provide a valid https://<host> URL.")

    # LL007: Unrestricted allowed file extensions (normalize leading dots)
    exts = env.get("LUBELOGGER_ALLOWED_FILE_EXTENSIONS", "")
    if exts:
        toks = [t.strip().lstrip(".").lower() for t in exts.split(",") if t.strip()]
        if "*" in toks or any(x in toks for x in ("html", "htm", "js", "svg", "exe", "sh")):
            add("LL007", "HIGH", "LUBELOGGER_ALLOWED_FILE_EXTENSIONS",
                f"Dangerous or wildcard file extensions permitted for upload ({exts}).",
                "Restrict uploads to safe receipt/document formats like .pdf,.png,.jpg,.jpeg,.csv.")

    # LL008: OIDC client secret weak if OIDC enabled
    if env.get("OpenIDConfig__ClientId") and is_weak_secret(env.get("OpenIDConfig__ClientSecret", ""), 16):
        add("LL008", "HIGH", "OpenIDConfig__ClientSecret",
            "OIDC ClientSecret is missing or weak.",
            "Set a strong random OIDC ClientSecret from your identity provider.")

    # LL009: Unencrypted SMTP credentials
    if env.get("MailConfig__EmailServer") and not is_truthy(env.get("MailConfig__UseSSL", "true")):
        add("LL009", "MEDIUM", "MailConfig__UseSSL",
            "SMTP MailConfig__UseSSL is disabled while an email server is configured.",
            "Set MailConfig__UseSSL=true to protect SMTP credentials and notifications in transit.")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    penalty = sum(weights.get(f["severity"], 5) for f in findings)
    score = max(0, 100 - penalty)
    return {"tool": "lubelogger-env-auditor", "score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    vuln = """
    export LUBELOGGER_ENABLE_AUTH="false" # inline comment
    LUBELOGGER_ROOT_PASSWORD=changeme123
    POSTGRES_CONNECTION="Host=db;Username=postgres;Password = postgres; SSL Mode = Disable"
    LUBELOGGER_OPEN_REGISTRATION=true
    LUBELOGGER_DOMAIN=http://cars.example.com
    LUBELOGGER_ALLOWED_FILE_EXTENSIONS=*, html
    OpenIDConfig__ClientId=lube-app
    OpenIDConfig__ClientSecret=secret
    MailConfig__EmailServer=smtp.example.com
    MailConfig__UseSSL=false
    """
    r_vuln = audit_env(vuln)
    ids = {f["rule_id"] for f in r_vuln["findings"]}
    assert {"LL001", "LL002", "LL003", "LL004", "LL005", "LL006", "LL007", "LL008", "LL009"}.issubset(ids), f"Missing rules: {ids}"
    assert r_vuln["score"] == 0

    hardened = """
    LUBELOGGER_ENABLE_AUTH=true
    POSTGRES_CONNECTION="Host=db;Username=lube;Password=Xy9#kLm2$pQr8!vWz4&n;SSL Mode=Require"
    LUBELOGGER_OPEN_REGISTRATION=false
    LUBELOGGER_DOMAIN=https://cars.example.com
    LUBELOGGER_ALLOWED_FILE_EXTENSIONS=.pdf,.png,.jpg,.jpeg,.csv
    OpenIDConfig__ClientId=lube-app
    OpenIDConfig__ClientSecret=9f8e7d6c5b4a3210fedcba9876543210
    MailConfig__EmailServer=smtp.example.com
    MailConfig__UseSSL=true
    """
    r_hard = audit_env(hardened)
    assert r_hard["finding_count"] == 0 and r_hard["score"] == 100, f"Unexpected hardened findings: {r_hard}"
    print(f"LUBELOGGER AUDITOR SELF-TEST PASS: vuln_findings={r_vuln['finding_count']}, hardened_score={r_hard['score']}")


def main():
    ap = argparse.ArgumentParser(description="Audit LubeLogger .env security configuration")
    ap.add_argument("file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide an .env file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_env(fh.read())
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Score: {res['score']}/100 ({res['finding_count']} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} {f['key']}: {f['message']}")


if __name__ == "__main__":
    main()
