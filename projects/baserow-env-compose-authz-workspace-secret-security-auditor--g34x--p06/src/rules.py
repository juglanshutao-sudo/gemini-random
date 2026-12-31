"""Baserow self-hosted offline security rules (CVE-2026-113359)."""
from __future__ import annotations
import os
import re
from typing import List
from .engine import Finding, collect_target_files, is_weak_secret, parse_compose_lines, parse_env_file, parse_semver

FIXED_BASEROW = (2, 3, 0)


def audit_path(target: str) -> List[Finding]:
    findings: List[Finding] = []
    for fpath in collect_target_files(target):
        rel = os.path.relpath(fpath, target) if os.path.isdir(target) else os.path.basename(fpath)
        lines = parse_compose_lines(fpath)
        for ln, text in lines:
            m = re.search(r"image:\s*['\"]?([^\s'\"]*baserow/baserow[^\s'\"]*)['\"]?", text, re.I)
            if m:
                img = m.group(1)
                if ":latest" in img or ":" not in img:
                    findings.append(Finding(
                        "BSR-001", "HIGH", "Unpinned Baserow container image tag",
                        rel, ln, img,
                        "Pin baserow/baserow to >= 2.3.0 to ensure unique_row_values authorization fix.",
                        cve="CVE-2026-113359", cwe="CWE-862",
                    ))
                else:
                    ver = parse_semver(img.split(":", 1)[1])
                    if ver and ver < FIXED_BASEROW:
                        findings.append(Finding(
                            "BSR-002", "CRITICAL", "Baserow < 2.3.0 vulnerable to cross-workspace unique_row_values authz bypass (CVE-2026-113359)",
                            rel, ln, img,
                            "Upgrade Baserow to >= 2.3.0 immediately to enforce workspace permission checks on unique_row_values.",
                            cve="CVE-2026-113359", cwe="CWE-862",
                        ))

        for ln, k, v in parse_env_file(fpath):
            ku = k.upper()
            if ku in ("SECRET_KEY", "BASEROW_JWT_SIGNING_KEY") and is_weak_secret(v, 32):
                findings.append(Finding(
                    "BSR-003", "CRITICAL", f"Weak or placeholder {ku}",
                    rel, ln, f"{k}=<redacted len={len(v)}>",
                    "Generate a 48+ character cryptographically random SECRET_KEY / JWT signing key.",
                    cwe="CWE-798",
                ))
            if ku == "BASEROW_PUBLIC_URL" and v.lower().startswith("http://") and "localhost" not in v.lower() and "127.0.0.1" not in v:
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
