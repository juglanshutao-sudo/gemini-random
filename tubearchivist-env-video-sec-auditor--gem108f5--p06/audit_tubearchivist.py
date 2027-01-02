#!/usr/bin/env python3
"""
TubeArchivist Self-Hosted Video Archival .env Security Auditor
Batch 108 (20270102-gem-108f5) — P06
Audits TubeArchivist .env configuration files for credential, transport, and runtime security risks.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_PASSWORDS = {
    "verysecret",
    "secret",
    "password",
    "changeme",
    "tubearchivist",
    "admin",
    "123456",
    "12345678",
    "elastic",
    "test",
}


def _is_local_host(host: str) -> bool:
    if not host:
        return False
    h = host.strip().lower().strip("[]")
    if h in {"localhost", "127.0.0.1", "::1", "archivist-es", "archivist-redis", "elasticsearch", "redis"}:
        return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_loopback or ip.is_private
    except ValueError:
        return False


def _is_weak_password(pw: str) -> bool:
    if not pw or len(pw) < 12:
        return True
    if pw.strip().lower() in WEAK_PASSWORDS:
        return True
    classes = sum(
        bool(re.search(pat, pw))
        for pat in (r"[a-z]", r"[A-Z]", r"[0-9]", r"[^a-zA-Z0-9]")
    )
    return classes < 3


def parse_env_text(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        if s.lower().startswith("export "):
            s = s[7:].strip()
        k, v = s.split("=", 1)
        vs = v.strip()
        if len(vs) >= 2 and vs[0] == vs[-1] and vs[0] in {"'", '"'}:
            vs = vs[1:-1]
        elif " #" in vs:
            vs = vs.split(" #", 1)[0].rstrip()
        out[k.strip()] = vs
    return out


def _add(findings: list[dict[str, Any]], rule_id: str, severity: str, title: str, detail: str, remediation: str) -> None:
    findings.append(
        {
            "rule_id": rule_id,
            "severity": severity,
            "title": title,
            "detail": detail,
            "remediation": remediation,
        }
    )


def audit_env(env: dict[str, str]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []

    ta_pw = env.get("TA_PASSWORD", "")
    es_pw = env.get("ELASTIC_PASSWORD", "")
    ta_user = env.get("TA_USERNAME", "").strip()

    # TA-001: TA_PASSWORD strength
    if _is_weak_password(ta_pw):
        _add(
            findings,
            "TA-001",
            "CRITICAL",
            "Weak, Default, or Missing TA_PASSWORD",
            "TA_PASSWORD is missing, uses the stock 'verysecret' value, or has fewer than 12 chars / 3 character classes.",
            "Set TA_PASSWORD to a unique >= 16-char high-entropy passphrase.",
        )

    # TA-002: ELASTIC_PASSWORD strength & separation
    if _is_weak_password(es_pw):
        _add(
            findings,
            "TA-002",
            "CRITICAL",
            "Weak, Default, or Missing ELASTIC_PASSWORD",
            "ELASTIC_PASSWORD is missing, default ('verysecret'), or fails password strength requirements.",
            "Set ELASTIC_PASSWORD to a unique >= 16-char passphrase distinct from TA_PASSWORD.",
        )
    elif ta_pw and es_pw == ta_pw:
        _add(
            findings,
            "TA-002",
            "HIGH",
            "Credential Reuse Between TubeArchivist and Elasticsearch",
            "ELASTIC_PASSWORD is identical to TA_PASSWORD, allowing lateral movement if one credential leaks.",
            "Use independent secrets for TA_PASSWORD and ELASTIC_PASSWORD.",
        )

    # TA-003: TA_HOST HTTPS & wildcard check
    ta_host = env.get("TA_HOST", "").strip()
    if not ta_host:
        _add(
            findings,
            "TA-003",
            "HIGH",
            "TA_HOST Not Configured",
            "TA_HOST is empty, which breaks Django ALLOWED_HOSTS/CSRF_TRUSTED_ORIGINS protection.",
            "Set TA_HOST to your explicit https:// domain (e.g. https://tube.example.com).",
        )
    else:
        for origin in [x.strip() for x in ta_host.split(",") if x.strip()]:
            if "*" in origin:
                _add(
                    findings,
                    "TA-003",
                    "CRITICAL",
                    "Wildcard Host in TA_HOST",
                    f"TA_HOST contains wildcard entry '{origin}', weakening HTTP Host header validation.",
                    "List exact canonical hostnames in TA_HOST without wildcards.",
                )
            parsed = urlparse(origin if "://" in origin else f"http://{origin}")
            if parsed.scheme == "http" and not _is_local_host(parsed.hostname or ""):
                _add(
                    findings,
                    "TA-003",
                    "HIGH",
                    "Non-HTTPS Public TA_HOST",
                    f"TA_HOST '{origin}' uses unencrypted HTTP for a non-local host.",
                    "Serve TubeArchivist behind HTTPS TLS termination and update TA_HOST to https://...",
                )

    # TA-004: ES_URL transport & embedded credentials
    es_url = env.get("ES_URL", "").strip()
    if es_url:
        parsed_es = urlparse(es_url)
        if parsed_es.username or parsed_es.password:
            _add(
                findings,
                "TA-004",
                "HIGH",
                "Credentials Embedded Directly in ES_URL",
                "ES_URL contains inline basic-auth credentials, risking exposure in startup logs and crash traces.",
                "Pass Elasticsearch credentials via ELASTIC_PASSWORD rather than embedding them in ES_URL.",
            )
        if parsed_es.scheme == "http" and not _is_local_host(parsed_es.hostname or ""):
            _add(
                findings,
                "TA-004",
                "HIGH",
                "Unencrypted Remote Elasticsearch Connection",
                f"ES_URL connects over plaintext HTTP to non-local host '{parsed_es.hostname}'.",
                "Use HTTPS or isolate Elasticsearch on an internal Docker bridge network.",
            )

    # TA-005: Redis connection authentication
    redis_con = (env.get("REDIS_CON") or env.get("REDIS_HOST") or "").strip()
    if redis_con:
        if redis_con.startswith("redis://") and "@" not in redis_con:
            parsed_r = urlparse(redis_con)
            if not _is_local_host(parsed_r.hostname or ""):
                _add(
                    findings,
                    "TA-005",
                    "HIGH",
                    "Unauthenticated Remote Redis Connection",
                    f"REDIS_CON points to non-local host '{parsed_r.hostname}' without authentication or TLS (rediss://).",
                    "Enable Redis requirepass/ACL, use rediss://, or confine Redis to an internal Docker network.",
                )
            else:
                _add(
                    findings,
                    "TA-005",
                    "LOW",
                    "Redis Connection Without Password",
                    "REDIS_CON uses unauthenticated redis:// on local/internal network.",
                    "Consider configuring Redis authentication and ensuring port 6379 is not published to the host.",
                )

    # TA-006: Debug flags
    for key in ("DJANGO_DEBUG", "TA_DEBUG", "DEBUG"):
        if env.get(key, "").strip().lower() in {"1", "true", "yes", "on"}:
            _add(
                findings,
                "TA-006",
                "HIGH",
                f"Debug Mode Enabled ({key})",
                f"{key} is enabled, exposing stack traces, internal settings, and expanded attack surface.",
                f"Set {key}=False or remove it in production.",
            )

    # TA-007: Default username
    if ta_user.lower() in {"tubearchivist", "admin", "root", "user"}:
        _add(
            findings,
            "TA-007",
            "MEDIUM",
            "Predictable Default TA_USERNAME",
            f"TA_USERNAME is set to common default '{ta_user}', aiding credential-stuffing attacks.",
            "Choose a non-default administrative username for TA_USERNAME.",
        )

    # TA-008: Root UID/GID execution
    if env.get("HOST_UID", "").strip() == "0" or env.get("HOST_GID", "").strip() == "0":
        _add(
            findings,
            "TA-008",
            "MEDIUM",
            "Container Configured with Root UID/GID (0)",
            "HOST_UID or HOST_GID is set to 0, granting unnecessary root file ownership inside volumes.",
            "Run TubeArchivist with a dedicated non-root UID/GID (e.g., 1000:1000).",
        )

    penalty = sum(SEVERITY_PENALTY.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - penalty)
    counts = {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    return {
        "auditor": "tubearchivist-env-video-sec-auditor",
        "score": score,
        "status": "PASS" if score >= 85 and counts["CRITICAL"] == 0 and counts["HIGH"] == 0 else "FAIL",
        "counts": counts,
        "findings": findings,
    }


def run_self_test() -> None:
    bad_env = parse_env_text(
        """
        TA_USERNAME=tubearchivist
        TA_PASSWORD=verysecret
        ELASTIC_PASSWORD=verysecret
        TA_HOST=http://tube.example.com,*
        ES_URL=http://elastic:verysecret@es.example.com:9200
        REDIS_CON=redis://redis.example.com:6379
        DJANGO_DEBUG=True
        HOST_UID=0
        """
    )
    res_bad = audit_env(bad_env)
    ids_bad = {f["rule_id"] for f in res_bad["findings"]}
    expected = {"TA-001", "TA-002", "TA-003", "TA-004", "TA-005", "TA-006", "TA-007", "TA-008"}
    assert expected.issubset(ids_bad), f"Missing rules: {expected - ids_bad}"
    assert res_bad["status"] == "FAIL" and res_bad["score"] == 0

    good_env = parse_env_text(
        """
        TA_USERNAME=archivist_ops_91
        TA_PASSWORD=V9#kL2$mP7!qR4xT8@wZ
        ELASTIC_PASSWORD=B4%nJ8^cH2&vF6*dG3!sK
        TA_HOST=https://tube.example.com
        ES_URL=http://archivist-es:9200
        REDIS_CON=redis://:R7pL2mK9xQ4w@archivist-redis:6379
        DJANGO_DEBUG=False
        HOST_UID=1000
        HOST_GID=1000
        """
    )
    res_good = audit_env(good_env)
    assert res_good["status"] == "PASS" and res_good["score"] == 100 and len(res_good["findings"]) == 0
    print(f"SELF_TEST_PASS: bad_findings={len(res_bad['findings'])}, bad_score={res_bad['score']}, good_score={res_good['score']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit TubeArchivist .env file for security misconfigurations.")
    ap.add_argument("--env", type=Path, help="Path to TubeArchivist .env file")
    ap.add_argument("--json", action="store_true", dest="as_json", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test suite")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.env:
        ap.error("--env is required unless --self-test is passed")

    try:
        env = parse_env_text(args.env.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading {args.env}: {exc}", file=sys.stderr)
        return 2
    report = audit_env(env)
    if args.as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"[TubeArchivist Audit] Score: {report['score']}/100 ({report['status']}) | Counts: {report['counts']}")
        for f in report["findings"]:
            print(f" - [{f['severity']}] {f['rule_id']} {f['title']}: {f['detail']}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
