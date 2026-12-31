#!/usr/bin/env python3
"""Stalwart Mail Server config.toml Security & Posture Auditor (stdlib tomllib)."""

import argparse
import ipaddress
import json
import sys
import tomllib
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, List


@dataclass
class Finding:
    rule_id: str
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    path: str
    message: str
    remediation: str


WEAK_SECRETS = {"admin", "password", "changeme", "secret", "123456", "stalwart", "root", ""}


def _get(cfg: dict, dotted: str, default: Any = None) -> Any:
    cur: Any = cfg
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return default
    return cur


def _extract_host(addr: str) -> str:
    s = addr.strip()
    if s.startswith("["):
        end = s.find("]")
        return s[1:end] if end != -1 else s
    if s.count(":") == 1:
        return s.split(":", 1)[0]
    if s.startswith(":::"):
        return "::"
    return s


def _is_wildcard_bind(val: Any) -> bool:
    if isinstance(val, str):
        host = _extract_host(val).strip()
        if host in {"", "*"}:
            return True
        try:
            return ipaddress.ip_address(host).is_unspecified
        except ValueError:
            return False
    if isinstance(val, list):
        return any(_is_wildcard_bind(x) for x in val)
    return False


def audit_config(cfg: dict) -> List[Finding]:
    findings: List[Finding] = []

    # 1. Weak or plaintext fallback admin secret
    fallback_secret = _get(cfg, "authentication.fallback-admin.secret")
    if fallback_secret is not None:
        s = str(fallback_secret).strip()
        is_hashed = s.startswith(("$argon2", "$2a$", "$2b$", "$5$", "$6$", "$pbkdf2")) and len(s) >= 20
        if not is_hashed and (s.lower() in WEAK_SECRETS or len(s) < 16):
            findings.append(Finding(
                "STW-001", "CRITICAL", "authentication.fallback-admin.secret",
                "Fallback admin secret is plaintext and weak or shorter than 16 characters.",
                "Use an Argon2id/bcrypt hash or a >=24-char random secret stored via environment reference."
            ))

    # 2. HTTP management/webadmin bound to 0.0.0.0 without TLS
    http_bind = _get(cfg, "server.listener.http.bind")
    http_tls = _get(cfg, "server.listener.http.tls.implicit", False)
    if http_bind and _is_wildcard_bind(http_bind) and not http_tls:
        findings.append(Finding(
            "STW-002", "HIGH", "server.listener.http.bind",
            f"Plaintext HTTP management listener is exposed on wildcard address ({http_bind}).",
            "Bind HTTP management to 127.0.0.1 or enable implicit TLS on HTTPS listener."
        ))

    # 3. SMTP submission missing TLS enforcement
    sub_bind = _get(cfg, "server.listener.submissions.bind") or _get(cfg, "server.listener.submission.bind")
    sub_tls_implicit = _get(cfg, "server.listener.submissions.tls.implicit", False) or _get(cfg, "server.listener.submission.tls.implicit", False)
    sub_tls_ignore = _get(cfg, "server.listener.submission.tls.ignore", False)
    sub_tls_block = _get(cfg, "server.listener.submission.tls")
    sub_tls_missing = _get(cfg, "server.listener.submission.bind") and _is_wildcard_bind(_get(cfg, "server.listener.submission.bind")) and not sub_tls_implicit and not sub_tls_block
    if sub_bind and (sub_tls_ignore or sub_tls_missing or (not sub_tls_implicit and _get(cfg, "server.listener.submission.tls.enable") is False)):
        findings.append(Finding(
            "STW-003", "HIGH", "server.listener.submission.tls",
            "SMTP submission listener disables or ignores TLS encryption.",
            "Enforce implicit TLS on port 465 (submissions) or mandatory STARTTLS on port 587."
        ))

    # 4. IMAP listener missing TLS
    imap_bind = _get(cfg, "server.listener.imap.bind")
    imap_tls = _get(cfg, "server.listener.imap.tls.implicit", False)
    if imap_bind and _is_wildcard_bind(imap_bind) and not imap_tls:
        findings.append(Finding(
            "STW-004", "HIGH", "server.listener.imap.tls.implicit",
            "Cleartext IMAP listener exposed on wildcard interface without implicit TLS.",
            "Use IMAPS (port 993) with tls.implicit = true and disable cleartext IMAP."
        ))

    # 5. Open relay risk: session.rcpt.relay enabled unconditionally
    relay = _get(cfg, "session.rcpt.relay")
    if relay is True or (isinstance(relay, str) and relay.strip().lower() == "true"):
        findings.append(Finding(
            "STW-005", "CRITICAL", "session.rcpt.relay",
            "Unconditional SMTP relay is enabled (open relay vulnerability).",
            "Restrict session.rcpt.relay to authenticated sessions or explicit internal CIDR expressions."
        ))

    # 6. DKIM signing disabled or absent
    dkim_sign = _get(cfg, "auth.dkim.sign")
    if not dkim_sign:
        findings.append(Finding(
            "STW-006", "MEDIUM", "auth.dkim.sign",
            "Outbound DKIM signing is not configured.",
            "Configure Ed25519/RSA DKIM keys under signature.<id> and enable auth.dkim.sign."
        ))

    # 7. DMARC / SPF inbound verification disabled
    dmarc_verify = _get(cfg, "auth.dmarc.verify")
    spf_ehlo = _get(cfg, "auth.spf.verify.ehlo")
    spf_mailfrom = _get(cfg, "auth.spf.verify.mail-from")
    if dmarc_verify == "disable" or spf_ehlo == "disable" or spf_mailfrom == "disable":
        findings.append(Finding(
            "STW-007", "HIGH", "auth.dmarc.verify / auth.spf.verify",
            "Inbound DMARC or SPF verification is explicitly disabled.",
            "Set auth.dmarc.verify = 'relaxed' or 'strict' and enable SPF verification."
        ))

    # 8. Missing TLS certificate / ACME configuration
    has_cert = bool(_get(cfg, "certificate")) or bool(_get(cfg, "acme"))
    if not has_cert:
        findings.append(Finding(
            "STW-008", "HIGH", "certificate / acme",
            "No TLS certificate or ACME auto-provisioning block is configured.",
            "Configure [acme.\"letsencrypt\"] or static [certificate.\"default\"] with valid cert/key paths."
        ))

    # 9. Missing fail2ban / brute-force protection
    fail2ban = _get(cfg, "server.blocked-ip") or _get(cfg, "authentication.rate-limit")
    if not fail2ban:
        findings.append(Finding(
            "STW-009", "MEDIUM", "authentication.rate-limit",
            "No authentication rate limiting or blocked-ip protection configured.",
            "Configure authentication.rate-limit or server.blocked-ip to throttle credential stuffing."
        ))

    # 10. Overly verbose trace logging
    log_level = str(_get(cfg, "tracer.stdout.level", _get(cfg, "tracer.log.level", "info"))).lower()
    if log_level in {"trace", "debug"}:
        findings.append(Finding(
            "STW-010", "LOW", "tracer.*.level",
            f"Verbose logging level '{log_level}' may leak sensitive mail metadata or headers.",
            "Set production log level to 'info' or 'warn'."
        ))

    return findings


def score_findings(findings: List[Finding]) -> int:
    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    return max(0, 100 - sum(weights.get(f.severity, 5) for f in findings))


def run_self_test() -> None:
    insecure_toml = """
[authentication.fallback-admin]
user = "admin"
secret = "changeme"

[server.listener.http]
bind = ["0.0.0.0:8080"]
protocol = "http"

[server.listener.submission]
bind = ["0.0.0.0:587"]
tls.ignore = true

[server.listener.imap]
bind = ["0.0.0.0:143"]
tls.implicit = false

[session.rcpt]
relay = true

[auth.dmarc]
verify = "disable"

[tracer.stdout]
level = "trace"
"""
    hardened_toml = """
[authentication.fallback-admin]
user = "admin"
secret = "$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$hashvalueplaceholder"

[server.listener.http]
bind = ["127.0.0.1:8080"]
protocol = "http"

[server.listener.submissions]
bind = ["0.0.0.0:465"]
tls.implicit = true

[server.listener.imaps]
bind = ["0.0.0.0:993"]
tls.implicit = true

[session.rcpt]
relay = "authenticated"

[auth.dkim]
sign = ["rsa-default"]

[auth.dmarc]
verify = "strict"

[auth.spf.verify]
ehlo = "relaxed"

[acme.letsencrypt]
directory = "https://acme-v02.api.letsencrypt.org/directory"

[authentication.rate-limit]
max-attempts = 5

[tracer.stdout]
level = "info"
"""
    f_bad = audit_config(tomllib.loads(insecure_toml))
    f_good = audit_config(tomllib.loads(hardened_toml))
    ids_bad = {f.rule_id for f in f_bad}
    assert len(f_bad) == 10, f"Expected 10 findings on insecure fixture, got {len(f_bad)}: {ids_bad}"
    assert len(f_good) == 0, f"Expected 0 findings on hardened fixture, got {f_good}"
    assert score_findings(f_bad) == 0
    assert score_findings(f_good) == 100
    assert not _is_wildcard_bind("10.0.0.0:8080")
    assert _is_wildcard_bind("[::0]:8080") and _is_wildcard_bind(":8080")
    print(f"SELF-TEST PASS: insecure={len(f_bad)} findings (score={score_findings(f_bad)}), hardened={len(f_good)} findings (score={score_findings(f_good)})")


def main() -> int:
    ap = argparse.ArgumentParser(description="Stalwart Mail Server config.toml security auditor")
    ap.add_argument("config", nargs="?", help="Path to Stalwart config.toml")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test fixtures")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.config:
        ap.error("Provide a config.toml path or --self-test")
    try:
        raw = Path(args.config).read_text(encoding="utf-8")
        cfg = tomllib.loads(raw)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"Error loading {args.config}: {exc}", file=sys.stderr)
        return 2
    findings = audit_config(cfg)
    score = score_findings(findings)
    if args.json:
        print(json.dumps({"score": score, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=False))
    else:
        print(f"Stalwart Security Score: {score}/100 ({len(findings)} findings)")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.path}): {f.message} -> {f.remediation}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
