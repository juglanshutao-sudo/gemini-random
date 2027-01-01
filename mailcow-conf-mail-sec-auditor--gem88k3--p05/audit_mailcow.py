#!/usr/bin/env python3
"""Offline security auditor for Mailcow mailcow.conf configuration files."""
import argparse
import ipaddress
import json
import sys

RULES = [
    ("MCW-001", "CRITICAL", "Exposed SQL/Redis ports on 0.0.0.0 or public IP"),
    ("MCW-002", "CRITICAL", "Default or weak DBPASS / DBROOT credentials"),
    ("MCW-003", "HIGH", "API_ALLOW_FROM wildcard or overly broad CIDR"),
    ("MCW-004", "HIGH", "Weak or placeholder API_KEY / API_KEY_READ_ONLY"),
    ("MCW-005", "HIGH", "ALLOW_ADMIN_EMAIL_LOGIN enabled (privilege boundary risk)"),
    ("MCW-006", "MEDIUM", "SKIP_LETS_ENCRYPT=y without external TLS verification"),
    ("MCW-007", "MEDIUM", "SKIP_CLAMD=y disables antivirus attachment scanning"),
    ("MCW-008", "MEDIUM", "Weak MAILCOW_PASS_SCHEME (prefer BLF-CRYPT / ARGON2ID)"),
    ("MCW-009", "LOW", "WATCHDOG_NOTIFY_EMAIL unset or placeholder"),
    ("MCW-010", "MEDIUM", "SKIP_HTTP_VERIFICATION=y or wildcard HTTP_BIND/HTTPS_BIND without ACME"),
]

WEAK_SECRETS = {"", "secret", "password", "changeme", "mailcow", "admin", "123456", "root"}
LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost"}


def _extract_host(bind_val: str) -> str:
    s = bind_val.strip()
    if not s:
        return ""
    if s.startswith("["):
        end = s.find("]")
        return s[1:end].strip().lower() if end != -1 else s.lower()
    if s.count(":") == 1:
        return s.rsplit(":", 1)[0].strip().lower()
    return s.lower()


def parse_env_conf(text: str) -> dict:
    cfg = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, raw_v = s.split("=", 1)
        v = raw_v.strip()
        if len(v) >= 2 and v[0] in ('"', "'"):
            quote = v[0]
            end_idx = v.find(quote, 1)
            if end_idx != -1:
                v = v[1:end_idx]
        else:
            hash_idx = v.find(" #")
            if hash_idx != -1:
                v = v[:hash_idx].strip()
            elif v.startswith("#"):
                v = ""
        cfg[k.strip()] = v
    return cfg


def _is_unrestricted_cidr(allow_from: str) -> bool:
    for raw_tok in allow_from.split(","):
        tok = raw_tok.strip()
        if not tok:
            continue
        if tok in ("*", "0.0.0.0", "::"):
            return True
        try:
            net = ipaddress.ip_network(tok, strict=False)
            if net.prefixlen == 0:
                return True
        except ValueError:
            if "0.0.0.0" in tok or "::/0" in tok or "*" in tok:
                return True
    return False


def audit_mailcow_text(text: str) -> dict:
    cfg = parse_env_conf(text)
    findings = []

    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    # MCW-001: SQL_PORT / REDIS_PORT exposure beyond loopback
    for key in ("SQL_PORT", "REDIS_PORT"):
        val = cfg.get(key, "")
        if val:
            host = _extract_host(val)
            if host not in LOOPBACK_HOSTS:
                add("MCW-001", "CRITICAL", "Database/Redis port exposed beyond loopback",
                    f"{key}={val} (host='{host}') is not bound to loopback.", f"Set {key}=127.0.0.1:<port>.")

    # MCW-002: DBPASS / DBROOT
    for key in ("DBPASS", "DBROOT"):
        val = cfg.get(key, "")
        if val.lower() in WEAK_SECRETS or len(val) < 16:
            add("MCW-002", "CRITICAL", f"Weak or missing {key}",
                f"{key} length={len(val)} is below 16 chars or uses a placeholder.",
                f"Generate a >=24-char random secret for {key}.")

    # MCW-003: API_ALLOW_FROM
    allow_from = cfg.get("API_ALLOW_FROM", "")
    if allow_from and _is_unrestricted_cidr(allow_from):
        add("MCW-003", "HIGH", "API_ALLOW_FROM permits unrestricted origins",
            f"API_ALLOW_FROM={allow_from} exposes the Mailcow admin API.",
            "Restrict API_ALLOW_FROM to specific admin IPs or VPN CIDRs.")

    # MCW-004: API_KEY
    for key in ("API_KEY", "API_KEY_READ_ONLY"):
        val = cfg.get(key, "")
        if val and (val.lower() in WEAK_SECRETS or len(val) < 24):
            add("MCW-004", "HIGH", f"Weak {key}",
                f"{key} is shorter than 24 characters or uses a weak placeholder.",
                f"Rotate {key} to a >=32-char high-entropy token.")

    # MCW-005: ALLOW_ADMIN_EMAIL_LOGIN
    if cfg.get("ALLOW_ADMIN_EMAIL_LOGIN", "n").lower() in ("y", "yes", "true", "1"):
        add("MCW-005", "HIGH", "ALLOW_ADMIN_EMAIL_LOGIN enabled",
            "Admins can impersonate user mailboxes directly via webmail.",
            "Set ALLOW_ADMIN_EMAIL_LOGIN=n in production.")

    # MCW-006: SKIP_LETS_ENCRYPT
    skip_le = cfg.get("SKIP_LETS_ENCRYPT", "n").lower() in ("y", "yes", "true", "1")
    if skip_le:
        add("MCW-006", "MEDIUM", "SKIP_LETS_ENCRYPT enabled",
            "Automatic ACME certificate renewal is disabled.",
            "Set SKIP_LETS_ENCRYPT=n or verify external reverse-proxy TLS automation.")

    # MCW-007: SKIP_CLAMD
    if cfg.get("SKIP_CLAMD", "n").lower() in ("y", "yes", "true", "1"):
        add("MCW-007", "MEDIUM", "ClamAV antivirus scanning disabled",
            "SKIP_CLAMD=y bypasses malware scanning on inbound/outbound attachments.",
            "Set SKIP_CLAMD=n on hosts with >=4 GB RAM.")

    # MCW-008: MAILCOW_PASS_SCHEME
    scheme = cfg.get("MAILCOW_PASS_SCHEME", "BLF-CRYPT").upper()
    if scheme in ("MD5", "MD5-CRYPT", "PLAIN-MD5", "SMD5", "PLAIN", "CRYPT", "DES-CRYPT", "SHA", "SHA256", "SHA256-CRYPT", "SSHA"):
        add("MCW-008", "MEDIUM", "Legacy password hash scheme",
            f"MAILCOW_PASS_SCHEME={scheme} lacks memory-hard / modern KDF protection.",
            "Use MAILCOW_PASS_SCHEME=BLF-CRYPT or ARGON2ID.")

    # MCW-009: WATCHDOG_NOTIFY_EMAIL
    notify = cfg.get("WATCHDOG_NOTIFY_EMAIL", "")
    if not notify or notify.endswith("@example.com") or "@" not in notify:
        add("MCW-009", "LOW", "WATCHDOG_NOTIFY_EMAIL unset or placeholder",
            f"WATCHDOG_NOTIFY_EMAIL='{notify}' will not alert operators on container failures.",
            "Set WATCHDOG_NOTIFY_EMAIL to a monitored operations address.")

    # MCW-010: SKIP_HTTP_VERIFICATION or wildcard HTTP_BIND/HTTPS_BIND when SKIP_LETS_ENCRYPT=y
    skip_http_ver = cfg.get("SKIP_HTTP_VERIFICATION", "n").lower() in ("y", "yes", "true", "1")
    wildcard_http = any(
        _extract_host(cfg.get(k, "")) in ("0.0.0.0", "::", "*")
        for k in ("HTTP_BIND", "HTTPS_BIND")
        if cfg.get(k, "")
    )
    if skip_http_ver or (wildcard_http and skip_le):
        add("MCW-010", "MEDIUM", "SKIP_HTTP_VERIFICATION enabled or wildcard HTTP/HTTPS bind without ACME",
            "ACME pre-flight HTTP challenge verification is skipped or HTTP_BIND/HTTPS_BIND is exposed on wildcard with SKIP_LETS_ENCRYPT=y.",
            "Set SKIP_HTTP_VERIFICATION=n and bind HTTP_BIND/HTTPS_BIND to loopback when behind an external TLS proxy.")

    sev_weight = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(sev_weight[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    insecure = """
    MAILCOW_HOSTNAME=mail.example.com
    SQL_PORT=0.0.0.0:13306
    REDIS_PORT=127.0.0.1.evil.com:7654
    DBPASS=changeme # inline comment
    DBROOT="root"
    API_KEY=shortkey
    API_ALLOW_FROM=1.2.3.4/0
    ALLOW_ADMIN_EMAIL_LOGIN=y
    SKIP_LETS_ENCRYPT=y
    SKIP_CLAMD=y
    MAILCOW_PASS_SCHEME=PLAIN-MD5
    WATCHDOG_NOTIFY_EMAIL=ops@example.com
    SKIP_HTTP_VERIFICATION=y
    """
    res_bad = audit_mailcow_text(insecure)
    ids = {f["id"] for f in res_bad["findings"]}
    expected = {f"MCW-{i:03d}" for i in range(1, 11)}
    assert expected.issubset(ids), f"Missing rules: {expected - ids}"
    assert res_bad["score"] == 0, f"Expected 0 score, got {res_bad['score']}"

    hardened = """
    MAILCOW_HOSTNAME=mail.corp.internal
    SQL_PORT=127.0.0.1:13306 # loopback only
    REDIS_PORT=[::1]:7654
    DBPASS="9f8e7d6c5b4a3928#17263544aabbccdd"
    DBROOT='1a2b3c4d5e6f708192a3b4c5d6e7f809'
    API_KEY=a1b2c3d4e5f60718293a4b5c6d7e8f90
    API_ALLOW_FROM=10.20.0.5/32
    ALLOW_ADMIN_EMAIL_LOGIN=n
    SKIP_LETS_ENCRYPT=n
    SKIP_CLAMD=n
    MAILCOW_PASS_SCHEME=BLF-CRYPT
    WATCHDOG_NOTIFY_EMAIL=secops@corp.internal
    SKIP_HTTP_VERIFICATION=n
    """
    res_ok = audit_mailcow_text(hardened)
    assert res_ok["total_findings"] == 0 and res_ok["score"] == 100, f"Hardened failed: {res_ok}"
    print(f"MAILCOW AUDITOR SELF-TEST PASS: insecure_findings={res_bad['total_findings']}, hardened_score={res_ok['score']}")


def main():
    p = argparse.ArgumentParser(description="Offline Mailcow mailcow.conf security auditor")
    p.add_argument("config", nargs="?", help="Path to mailcow.conf")
    p.add_argument("--json", action="store_true", help="Output JSON")
    p.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = p.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        p.error("Provide path to mailcow.conf or use --self-test")
    try:
        with open(args.config, "r", encoding="utf-8") as fh:
            res = audit_mailcow_text(fh.read())
    except (OSError, ValueError) as exc:
        print(f"Error reading/auditing {args.config}: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Mailcow Security Score: {res['score']}/100 ({res['total_findings']} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['id']} {f['title']}: {f['detail']} -> {f['remediation']}")


if __name__ == "__main__":
    main()
