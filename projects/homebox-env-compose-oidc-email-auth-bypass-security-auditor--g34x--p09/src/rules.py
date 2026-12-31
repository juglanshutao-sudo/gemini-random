"""Homebox inventory offline security rules (CVE-2026-144598 OIDC auth bypass)."""
from __future__ import annotations
import os
import re
from typing import List
from .engine import Finding, collect_target_files, is_weak_secret, parse_compose_lines, parse_env_file, parse_semver

FIXED_HOMEBOX = (0, 27, 2)


def audit_path(target: str) -> List[Finding]:
    findings: List[Finding] = []
    for fpath in collect_target_files(target):
        rel = os.path.relpath(fpath, target) if os.path.isdir(target) else os.path.basename(fpath)
        lines = parse_compose_lines(fpath)
        for ln, text in lines:
            m = re.search(r"image:\s*['\"]?([^\s'\"]*homebox[^\s'\"]*)['\"]?", text, re.I)
            if m:
                img = m.group(1)
                if ":latest" in img or ":" not in img:
                    findings.append(Finding(
                        "HBX-001", "HIGH", "Unpinned Homebox container image tag",
                        rel, ln, img,
                        "Pin ghcr.io/sysadminsmedia/homebox to >= 0.27.2.",
                        cve="CVE-2026-144598", cwe="CWE-287",
                    ))
                else:
                    ver = parse_semver(img.split(":", 1)[1])
                    if ver and (0, 22, 0) <= ver < FIXED_HOMEBOX:
                        findings.append(Finding(
                            "HBX-002", "CRITICAL", "Homebox 0.22.0-0.27.1 vulnerable to OIDC unverified-email account takeover (CVE-2026-144598)",
                            rel, ln, img,
                            "Upgrade Homebox to >= 0.27.2 where LoginOIDC enforces email_verified before account linking.",
                            cve="CVE-2026-144598", cwe="CWE-287",
                        ))

        env_map = {}
        for ln, k, v in parse_env_file(fpath):
            ku = k.upper()
            env_map[ku] = (ln, v)
            if ku == "HBOX_OIDC_ENABLED" and v.lower() in ("true", "1", "yes"):
                # Check alongside auto-register & verify email settings
                pass
            if ku == "HBOX_OIDC_VERIFY_EMAIL" and v.lower() in ("false", "0", "no"):
                findings.append(Finding(
                    "HBX-003", "CRITICAL", "OIDC email verification explicitly disabled (CVE-2026-144598)",
                    rel, ln, f"{k}={v}",
                    "Set HBOX_OIDC_VERIFY_EMAIL=true so unverified IdP emails cannot hijack local/superuser accounts.",
                    cve="CVE-2026-144598", cwe="CWE-287",
                ))
            if ku == "HBOX_OPTIONS_ALLOW_REGISTRATION" and v.lower() in ("true", "1", "yes"):
                findings.append(Finding(
                    "HBX-004", "HIGH", "Public self-registration enabled in Homebox",
                    rel, ln, f"{k}={v}",
                    "Set HBOX_OPTIONS_ALLOW_REGISTRATION=false for private household/team inventories.",
                    cwe="CWE-284",
                ))
            if ku in ("HBOX_OIDC_CLIENT_SECRET", "HBOX_MAILER_PASSWORD") and is_weak_secret(v, 20):
                findings.append(Finding(
                    "HBX-005", "HIGH", f"Weak or placeholder secret for {ku}",
                    rel, ln, f"{k}=<redacted len={len(v)}>",
                    "Rotate secret to a 32+ character random value and inject via Docker secrets.",
                    cwe="CWE-798",
                ))
            if ku == "HBOX_OIDC_ISSUER_URL" and v.lower().startswith("http://"):
                findings.append(Finding(
                    "HBX-006", "HIGH", "OIDC issuer URL uses plaintext HTTP",
                    rel, ln, f"{k}={v}",
                    "Use an HTTPS OIDC issuer URL to prevent token interception and MITM.",
                    cwe="CWE-319",
                ))

        if "HBOX_OIDC_ENABLED" in env_map and env_map["HBOX_OIDC_ENABLED"][1].lower() in ("true", "1", "yes"):
            if "HBOX_OIDC_VERIFY_EMAIL" not in env_map:
                findings.append(Finding(
                    "HBX-007", "HIGH", "OIDC enabled without explicit HBOX_OIDC_VERIFY_EMAIL=true",
                    rel, env_map["HBOX_OIDC_ENABLED"][0], "HBOX_OIDC_ENABLED=true (missing HBOX_OIDC_VERIFY_EMAIL)",
                    "Explicitly set HBOX_OIDC_VERIFY_EMAIL=true and upgrade to Homebox >= 0.27.2.",
                    cve="CVE-2026-144598", cwe="CWE-287",
                ))
    return findings
