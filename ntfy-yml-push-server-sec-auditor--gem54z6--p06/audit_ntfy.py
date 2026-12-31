#!/usr/bin/env python3
"""ntfy Self-Hosted Push Notification server.yml Security Auditor (v1.0).

Audits ntfy server.yml configurations for open read-write relay access,
missing auth-file, unencrypted base-url, public signup, reverse-proxy
IP spoofing risk, and missing DoS/attachment rate limits.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

import yaml


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def _is_loopback(host: str) -> bool:
    return (host or "").lower().strip("[]") in {"localhost", "127.0.0.1", "::1"}


def audit_config(cfg: Dict[str, Any]) -> List[Finding]:
    findings: List[Finding] = []
    if not isinstance(cfg, dict):
        return [Finding("NTFY-INVALID", "CRITICAL", "$", "Config must be a YAML mapping.", "Provide valid server.yml.")]

    # 1. Default open access
    default_acc = str(cfg.get("auth-default-access", "read-write")).strip().lower()
    if default_acc != "deny-all":
        findings.append(Finding(
            "NTFY-OPEN-RELAY", "CRITICAL", "auth-default-access",
            f"auth-default-access is '{default_acc}'; unauthenticated users can access or publish topics.",
            "Set auth-default-access: deny-all and configure auth-file with explicit ACLs.",
        ))

    # 2. Missing auth-file
    if not str(cfg.get("auth-file", "")).strip():
        findings.append(Finding(
            "NTFY-NO-AUTHFILE", "HIGH", "auth-file",
            "auth-file is not configured; user/token authentication is disabled.",
            "Set auth-file: /var/lib/ntfy/user.db and enable-login: true.",
        ))

    # 3. Public signup
    if cfg.get("enable-signup") is True:
        findings.append(Finding(
            "NTFY-OPEN-SIGNUP", "HIGH", "enable-signup",
            "enable-signup is true, allowing arbitrary public account creation.",
            "Set enable-signup: false and provision users via CLI.",
        ))

    # 4. HTTPS base-url
    base_url = str(cfg.get("base-url", "")).strip()
    if base_url:
        p = urlparse(base_url)
        if p.scheme != "https" and not _is_loopback(p.hostname or ""):
            findings.append(Finding(
                "NTFY-HTTP-BASE", "HIGH", "base-url",
                f"Non-HTTPS base-url configured: {base_url}.",
                "Serve ntfy over https:// behind TLS termination.",
            ))

    # 5. Behind proxy header spoofing
    if cfg.get("behind-proxy") is True:
        trusted = cfg.get("proxy-trusted-hosts")
        if not trusted or (isinstance(trusted, str) and "*" in trusted) or (isinstance(trusted, list) and any("*" in str(x) for x in trusted)):
            findings.append(Finding(
                "NTFY-PROXY-SPOOF", "HIGH", "proxy-trusted-hosts",
                "behind-proxy is true without explicit proxy-trusted-hosts; X-Forwarded-For can be spoofed to bypass rate limits.",
                "Pin proxy-trusted-hosts to your reverse proxy IP/CIDR (e.g., 127.0.0.1).",
            ))

    # 6. Upstream third-party relay disclosure
    upstream = str(cfg.get("upstream-base-url", "")).strip()
    if upstream and (urlparse(upstream).hostname or "").lower() in {"ntfy.sh"} or (urlparse(upstream).hostname or "").lower().endswith(".ntfy.sh"):
        findings.append(Finding(
            "NTFY-UPSTREAM-PUBLIC", "LOW", "upstream-base-url",
            "upstream-base-url relays iOS push wakes via public ntfy.sh.",
            "Review privacy requirements or disable upstream-base-url for air-gapped deployments.",
        ))

    # 7. DoS / attachment limits
    if str(cfg.get("attachment-total-size-limit", "")).strip() in {"", "0", "0B", "0M"}:
        findings.append(Finding(
            "NTFY-NO-ATTACH-LIMIT", "MEDIUM", "attachment-total-size-limit",
            "attachment-total-size-limit is unset; unbounded disk growth risk.",
            "Configure explicit attachment-total-size-limit and attachment-file-size-limit.",
        ))

    return findings


def run_self_test() -> None:
    bad = """
base-url: http://ntfy.corp.example
auth-default-access: read-write
enable-signup: true
behind-proxy: true
upstream-base-url: https://ntfy.sh
"""
    f_bad = audit_config(yaml.safe_load(bad))
    ids = {f.rule_id for f in f_bad}
    for req in ("NTFY-OPEN-RELAY", "NTFY-NO-AUTHFILE", "NTFY-OPEN-SIGNUP",
                "NTFY-HTTP-BASE", "NTFY-PROXY-SPOOF", "NTFY-UPSTREAM-PUBLIC", "NTFY-NO-ATTACH-LIMIT"):
        assert req in ids, f"Missing {req}; got {ids}"

    good = """
base-url: https://ntfy.corp.example
auth-file: /var/lib/ntfy/user.db
auth-default-access: deny-all
enable-login: true
enable-signup: false
behind-proxy: true
proxy-trusted-hosts: 127.0.0.1
attachment-total-size-limit: 1G
"""
    f_ok = audit_config(yaml.safe_load(good))
    assert len(f_ok) == 0, f"Expected 0 findings on hardened config, got {f_ok}"
    print(f"NTFY SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_ok)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="ntfy server.yml security auditor")
    ap.add_argument("config_file", nargs="?", help="Path to server.yml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        ap.error("Provide config_file or --self-test")
    findings = audit_config(yaml.safe_load(Path(args.config_file).read_text(encoding="utf-8")))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message} -> {f.remediation}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
