#!/usr/bin/env python3
"""docker-mailserver (mailserver.env) Security Configuration Auditor."""
import argparse
import json
from pathlib import Path

SEVERITY_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}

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
        v = v.strip()
        if v and v[0] in ('"', "'"):
            q = v[0]
            end = v.find(q, 1)
            v = v[1:end] if end != -1 else v[1:]
        else:
            if " #" in v:
                v = v.split(" #", 1)[0].strip()
            elif "\t#" in v:
                v = v.split("\t#", 1)[0].strip()
        env[k.strip()] = v
    return env

def audit_mailserver_env(text: str) -> dict:
    e = parse_env(text)
    findings = []

    def add(rule_id, severity, cwe, title, detail, remediation):
        findings.append({
            "rule_id": rule_id, "severity": severity, "cwe": cwe,
            "title": title, "detail": detail, "remediation": remediation
        })

    # DMS-001: SSL_TYPE missing or self-signed
    ssl_type = e.get("SSL_TYPE", "").lower()
    if ssl_type in ("", "none"):
        add("DMS-001", "CRITICAL", "CWE-319", "SMTP/IMAP TLS disabled (SSL_TYPE unset)",
            "SSL_TYPE is empty; mail credentials and messages traverse in cleartext.",
            "Set SSL_TYPE=letsencrypt or SSL_TYPE=manual with valid CA-signed certificates.")
    elif ssl_type == "self-signed":
        add("DMS-002", "HIGH", "CWE-295", "Self-signed TLS certificate in use",
            "SSL_TYPE=self-signed fails DANE/MTA-STS and triggers client MITM warnings.",
            "Use SSL_TYPE=letsencrypt or CA-issued manual certs.")

    # DMS-003: Weak TLS_LEVEL
    tls_level = e.get("TLS_LEVEL", "modern").lower()
    if tls_level not in ("modern", "intermediate"):
        add("DMS-003", "HIGH", "CWE-327", f"Non-hardened TLS_LEVEL={tls_level}",
            "Legacy TLS levels allow weak ciphers.",
            "Set TLS_LEVEL=modern (TLS 1.3 / strong TLS 1.2).")

    # DMS-004: Open relay risk via PERMIT_DOCKER
    permit_docker = e.get("PERMIT_DOCKER", "none").lower()
    if permit_docker in ("host", "network", "connected-networks"):
        add("DMS-004", "CRITICAL", "CWE-284", f"PERMIT_DOCKER={permit_docker} creates internal open-relay risk",
            "Any compromised container/proxy on the Docker bridge can relay unauthenticated mail.",
            "Set PERMIT_DOCKER=none and require authenticated submission (port 465/587).")

    # DMS-005: Spoof protection disabled
    if e.get("SPOOF_PROTECTION", "0") != "1":
        add("DMS-005", "HIGH", "CWE-290", "SPOOF_PROTECTION disabled",
            "Authenticated users can forge arbitrary envelope/header From addresses.",
            "Set SPOOF_PROTECTION=1.")

    # DMS-006: Fail2Ban brute-force protection disabled
    if e.get("ENABLE_FAIL2BAN", "0") != "1":
        add("DMS-006", "HIGH", "CWE-307", "ENABLE_FAIL2BAN disabled",
            "SMTP/IMAP authentication endpoints lack automated brute-force banning.",
            "Set ENABLE_FAIL2BAN=1 (with NET_ADMIN capability).")

    # DMS-007: Anti-spam / DKIM / DMARC / SPF stack disabled
    rspamd = e.get("ENABLE_RSPAMD", "0") == "1"
    sa = e.get("ENABLE_SPAMASSASSIN", "0") == "1"
    if not rspamd and not sa:
        add("DMS-007", "MEDIUM", "CWE-693", "No anti-spam filter enabled (Rspamd/SpamAssassin)",
            "Both ENABLE_RSPAMD and ENABLE_SPAMASSASSIN are disabled.",
            "Enable ENABLE_RSPAMD=1 (recommended modern stack) or ENABLE_SPAMASSASSIN=1.")

    if not rspamd:
        if e.get("ENABLE_OPENDKIM", "0") != "1":
            add("DMS-008", "HIGH", "CWE-345", "DKIM signing/verification disabled",
                "ENABLE_OPENDKIM=0 and Rspamd is off; outbound mail lacks cryptographic DKIM signatures.",
                "Set ENABLE_RSPAMD=1 or ENABLE_OPENDKIM=1.")
        if e.get("ENABLE_OPENDMARC", "0") != "1":
            add("DMS-009", "HIGH", "CWE-345", "DMARC enforcement disabled",
                "ENABLE_OPENDMARC=0 and Rspamd is off; inbound spoofing is not checked against DMARC.",
                "Set ENABLE_RSPAMD=1 or ENABLE_OPENDMARC=1.")
        if e.get("ENABLE_POLICYD_SPF", "0") != "1":
            add("DMS-010", "MEDIUM", "CWE-345", "SPF verification disabled",
                "ENABLE_POLICYD_SPF=0 and Rspamd is off.",
                "Set ENABLE_RSPAMD=1 or ENABLE_POLICYD_SPF=1.")

    # DMS-011: Verbose debug logging in production
    if e.get("LOG_LEVEL", "info").lower() in ("debug", "trace"):
        add("DMS-011", "LOW", "CWE-532", f"Verbose LOG_LEVEL={e.get('LOG_LEVEL')} may leak PII/headers",
            "Debug/trace logs capture sensitive mail metadata and SASL diagnostics.",
            "Set LOG_LEVEL=info or warn in production.")

    deduction = sum(SEVERITY_WEIGHT.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - deduction)
    return {
        "tool": "docker-mailserver-env-sec-auditor",
        "score": score,
        "risk_level": "CRITICAL" if score < 40 else ("HIGH" if score < 70 else ("MEDIUM" if score < 90 else "LOW")),
        "finding_count": len(findings),
        "findings": findings,
    }

VULN_ENV = """
SSL_TYPE=
TLS_LEVEL=legacy
PERMIT_DOCKER=host
SPOOF_PROTECTION=0
ENABLE_FAIL2BAN=0
ENABLE_RSPAMD=0
ENABLE_SPAMASSASSIN=0
ENABLE_OPENDKIM=0
ENABLE_OPENDMARC=0
ENABLE_POLICYD_SPF=0
LOG_LEVEL=debug
"""

HARD_ENV = """
SSL_TYPE=letsencrypt
TLS_LEVEL=modern
PERMIT_DOCKER=none
SPOOF_PROTECTION=1
ENABLE_FAIL2BAN=1
ENABLE_RSPAMD=1
LOG_LEVEL=info
"""

def self_test():
    v = audit_mailserver_env(VULN_ENV)
    h = audit_mailserver_env(HARD_ENV)
    assert v["finding_count"] == 10 and v["score"] == 0, f"Unexpected vuln: {v}"
    assert h["finding_count"] == 0 and h["score"] == 100, f"Unexpected hard: {h}"
    print(f"MAILSERVER AUDITOR SELF-TEST PASS (vuln={v['finding_count']} findings/score={v['score']}, hardened={h['finding_count']} findings/score={h['score']})")

def main():
    ap = argparse.ArgumentParser(description="Audit docker-mailserver mailserver.env for security risks")
    ap.add_argument("config", nargs="?", help="Path to mailserver.env")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide a mailserver.env path or --self-test")
    res = audit_mailserver_env(Path(args.config).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Score: {res['score']}/100 ({res['risk_level']}) — {res['finding_count']} findings")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['cwe']}): {f['title']} -> {f['remediation']}")

if __name__ == "__main__":
    main()
