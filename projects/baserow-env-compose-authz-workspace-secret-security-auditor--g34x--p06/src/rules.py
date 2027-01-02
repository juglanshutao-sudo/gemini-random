"""Baserow self-hosted offline security rules (V2 hardened, CVE-2026-113359)."""
from __future__ import annotations
import os
import re
from typing import List
from urllib.parse import urlparse
from .engine import Finding, collect_target_files, is_weak_secret, parse_compose_lines, parse_env_entries, parse_image_ref, parse_semver, version_tuple

FIXED_BASEROW = version_tuple(2, 3, 0)


def audit_path(target: str) -> List[Finding]:
    findings: List[Finding] = []
    for fpath in collect_target_files(target):
        rel = os.path.relpath(fpath, target) if os.path.isdir(target) else os.path.basename(fpath)
        low = os.path.basename(fpath).lower()
        if low.endswith((".yml", ".yaml")):
            for ln, text in parse_compose_lines(fpath):
                m = re.search(r"image:\s*['\"]?([^\s'\"]*baserow/baserow[^\s'\"]*)['\"]?", text, re.I)
                if m:
                    img = m.group(1)
                    _, tag, digest = parse_image_ref(img)
                    if tag is None and digest:
                        findings.append(Finding(
                            "BSR-001", "INFO", "Baserow image pinned by digest only (verify version >= 2.3.0)",
                            rel, ln, img,
                            "Include version tag alongside digest (e.g., baserow/baserow:2.3.0@sha256:...).",
                            cve="CVE-2026-113359", cwe="CWE-862",
                        ))
                    elif not tag or tag.lower() in ("latest", "stable"):
                        findings.append(Finding(
                            "BSR-001", "HIGH", "Unpinned Baserow container image tag",
                            rel, ln, img,
                            "Pin baserow/baserow to >= 2.3.0 to ensure unique_row_values authorization fix.",
                            cve="CVE-2026-113359", cwe="CWE-862",
                        ))
                    else:
                        ver = parse_semver(tag)
                        if ver and ver < FIXED_BASEROW:
                            findings.append(Finding(
                                "BSR-002", "CRITICAL", "Baserow < 2.3.0 vulnerable to cross-workspace unique_row_values authz bypass (CVE-2026-113359)",
                                rel, ln, img,
                                "Upgrade Baserow to >= 2.3.0 immediately to enforce workspace permission checks on unique_row_values.",
                                cve="CVE-2026-113359", cwe="CWE-862",
                            ))

        for ln, k, v in parse_env_entries(fpath):
            ku = k.upper()
            if ku in ("SECRET_KEY", "BASEROW_JWT_SIGNING_KEY") and is_weak_secret(v, 32):
                findings.append(Finding(
                    "BSR-003", "CRITICAL", f"Weak or placeholder {ku}",
                    rel, ln, f"{k}=<redacted len={len(v)}>",
                    "Generate a 48+ character cryptographically random SECRET_KEY / JWT signing key.",
                    cwe="CWE-798",
                ))
            if ku == "BASEROW_PUBLIC_URL":
                parsed = urlparse(v)
                if parsed.scheme.lower() == "http" and (parsed.hostname or "").lower() not in ("localhost", "127.0.0.1", "::1"):
                    findings.append(Finding(
                        "BSR-004", "HIGH", "Baserow public URL uses plaintext HTTP",
                        rel, ln, f"{k}={v}",
                        "Serve Baserow over HTTPS (BASEROW_PUBLIC_URL=https://...) to protect JWTs and API tokens.",
                        cwe="CWE-319",
                    ))
            if ku == "BASEROW_ALLOW_SIGNUP" and v.lower() in ("true", "1", "yes"):
                findings.append(Finding(
                    "BSR-005", "MEDIUM", "Open public account registration enabled (increases cross-workspace exposure)",
                    rel, ln, f"{k}={v}",
                    "Disable public signup or restrict registration domains in private team deployments.",
                    cve="CVE-2026-113359", cwe="CWE-284",
                ))
            if ku in ("DEBUG", "BASEROW_BACKEND_DEBUG") and v.lower() in ("true", "1", "on"):
                findings.append(Finding(
                    "BSR-006", "HIGH", "Django DEBUG mode enabled in Baserow",
                    rel, ln, f"{k}={v}",
                    "Set DEBUG=false in production to prevent traceback and environment variable leaks.",
                    cwe="CWE-215",
                ))
    return findings
