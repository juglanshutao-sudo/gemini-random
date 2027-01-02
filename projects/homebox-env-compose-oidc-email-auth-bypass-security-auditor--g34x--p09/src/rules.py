"""Homebox inventory offline security rules (V2 hardened, cross-file OIDC correlation, CVE-2026-144598)."""
from __future__ import annotations
import os
import re
from typing import Dict, List, Tuple
from .engine import Finding, collect_target_files, is_weak_secret, parse_compose_lines, parse_env_entries, parse_image_ref, parse_semver, version_tuple

MIN_AFFECTED_HOMEBOX = (0, 22, 0, 0, 0)  # Includes 0.22.0-rc.2
FIXED_HOMEBOX = version_tuple(0, 27, 2)


def audit_path(target: str) -> List[Finding]:
    findings: List[Finding] = []
    # Aggregate env vars across entire deployment directory (Compose inline overrides .env)
    merged_env: Dict[str, Tuple[str, int, str]] = {}

    files = collect_target_files(target)
    # Process .env before compose so Compose takes precedence in merged_env
    files.sort(key=lambda p: (1 if p.lower().endswith((".yml", ".yaml")) else 0, p))

    for fpath in files:
        rel = os.path.relpath(fpath, target) if os.path.isdir(target) else os.path.basename(fpath)
        low = os.path.basename(fpath).lower()
        if low.endswith((".yml", ".yaml")):
            for ln, text in parse_compose_lines(fpath):
                m = re.search(r"image:\s*['\"]?([^\s'\"]*homebox[^\s'\"]*)['\"]?", text, re.I)
                if m:
                    img = m.group(1)
                    _, tag, digest = parse_image_ref(img)
                    if tag is None and digest:
                        findings.append(Finding(
                            "HBX-001", "INFO", "Homebox image pinned by digest only (verify version >= 0.27.2)",
                            rel, ln, img,
                            "Include explicit version tag alongside digest (e.g., homebox:0.27.2@sha256:...).",
                            cve="CVE-2026-144598", cwe="CWE-287",
                        ))
                    elif not tag or tag.lower() in ("latest", "stable"):
                        findings.append(Finding(
                            "HBX-001", "HIGH", "Unpinned Homebox container image tag",
                            rel, ln, img,
                            "Pin ghcr.io/sysadminsmedia/homebox to >= 0.27.2.",
                            cve="CVE-2026-144598", cwe="CWE-287",
                        ))
                    else:
                        ver = parse_semver(tag)
                        if ver and MIN_AFFECTED_HOMEBOX <= ver < FIXED_HOMEBOX:
                            findings.append(Finding(
                                "HBX-002", "CRITICAL", "Homebox 0.22.0-rc.2 through 0.27.1 vulnerable to OIDC unverified-email takeover (CVE-2026-144598)",
                                rel, ln, img,
                                "Upgrade Homebox to >= 0.27.2 where LoginOIDC enforces email_verified before account linking.",
                                cve="CVE-2026-144598", cwe="CWE-287",
                            ))

        for ln, k, v in parse_env_entries(fpath):
            ku = k.upper()
            merged_env[ku] = (rel, ln, v)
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

    if "HBOX_OIDC_ENABLED" in merged_env and merged_env["HBOX_OIDC_ENABLED"][2].lower() in ("true", "1", "yes"):
        if "HBOX_OIDC_VERIFY_EMAIL" not in merged_env:
            rel_o, ln_o, _ = merged_env["HBOX_OIDC_ENABLED"]
            findings.append(Finding(
                "HBX-007", "HIGH", "OIDC enabled without explicit HBOX_OIDC_VERIFY_EMAIL=true across deployment",
                rel_o, ln_o, "HBOX_OIDC_ENABLED=true (missing HBOX_OIDC_VERIFY_EMAIL)",
                "Explicitly set HBOX_OIDC_VERIFY_EMAIL=true and upgrade to Homebox >= 0.27.2.",
                cve="CVE-2026-144598", cwe="CWE-287",
            ))
    return findings
