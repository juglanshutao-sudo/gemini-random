"""Offline Gitea app.ini Security Auditor (V1)."""
from __future__ import annotations

import argparse
import configparser
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

RULE_CATALOG = {
    "GITEA-SEC-001": "Weak/default SECRET_KEY or INSTALL_LOCK = false in [security].",
    "GITEA-TLS-001": "Plaintext HTTP protocol or COOKIE_SECURE = false.",
    "GITEA-REG-001": "Open self-registration enabled (DISABLE_REGISTRATION = false).",
    "GITEA-SSRF-001": "Webhook ALLOWED_HOST_LIST permits wildcard '*' or private/loopback networks.",
    "GITEA-AUTH-001": "REQUIRE_SIGNIN_VIEW = false or weak PASSWORD_HASH_ALGO (md5/sha1/sha256).",
}


def audit_gitea_ini(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    cp = configparser.ConfigParser(interpolation=None)
    cp.read_string(text)

    if cp.has_section("security"):
        sk = cp.get("security", "SECRET_KEY", fallback="").strip()
        if not sk or len(sk) < 16 or sk.lower() in ("changeme", "secret", "gitea"):
            findings.append({"rule_id": "GITEA-SEC-001", "severity": "CRITICAL", "line": 1,
                             "message": "Missing or weak [security] SECRET_KEY."})
        if cp.get("security", "INSTALL_LOCK", fallback="true").strip().lower() == "false":
            findings.append({"rule_id": "GITEA-SEC-001", "severity": "CRITICAL", "line": 1,
                             "message": "[security] INSTALL_LOCK is false (re-installation hijack risk)."})
        algo = cp.get("security", "PASSWORD_HASH_ALGO", fallback="pbkdf2").strip().lower()
        if algo in ("md5", "sha1", "sha256"):
            findings.append({"rule_id": "GITEA-AUTH-001", "severity": "HIGH", "line": 1,
                             "message": f"Weak PASSWORD_HASH_ALGO '{algo}'; use argon2 or pbkdf2."})

    if cp.get("server", "PROTOCOL", fallback="https").strip().lower() == "http":
        findings.append({"rule_id": "GITEA-TLS-001", "severity": "HIGH", "line": 1,
                         "message": "[server] PROTOCOL is plaintext http."})
    if cp.get("session", "COOKIE_SECURE", fallback="true").strip().lower() == "false":
        findings.append({"rule_id": "GITEA-TLS-001", "severity": "HIGH", "line": 1,
                         "message": "[session] COOKIE_SECURE is false."})

    if cp.get("service", "DISABLE_REGISTRATION", fallback="false").strip().lower() == "false":
        findings.append({"rule_id": "GITEA-REG-001", "severity": "MEDIUM", "line": 1,
                         "message": "[service] DISABLE_REGISTRATION is false (open registration)."})

    wh = cp.get("webhook", "ALLOWED_HOST_LIST", fallback="external").strip().lower()
    if any(tok.strip() in ("*", "private", "loopback") for tok in wh.split(",")):
        findings.append({"rule_id": "GITEA-SSRF-001", "severity": "CRITICAL", "line": 1,
                         "message": f"[webhook] ALLOWED_HOST_LIST='{wh}' enables SSRF to internal networks."})

    return findings


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Gitea app.ini security.")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args(argv)
    findings = audit_gitea_ini(args.config.read_text(encoding="utf-8"))
    print(json.dumps(findings, indent=2) if args.format == "json" else "\n".join(f"[{f['severity']}] {f['rule_id']}: {f['message']}" for f in findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
