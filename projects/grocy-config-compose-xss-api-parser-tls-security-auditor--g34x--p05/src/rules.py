"""Grocy offline deployment & configuration security rules (CVE-2026-71236)."""
from __future__ import annotations
import os
import re
from typing import List
from .engine import Finding, collect_target_files, parse_compose_lines, parse_env_file, parse_semver

FIXED_GROCY = (4, 5, 1)


def audit_path(target: str) -> List[Finding]:
    findings: List[Finding] = []
    for fpath in collect_target_files(target):
        rel = os.path.relpath(fpath, target) if os.path.isdir(target) else os.path.basename(fpath)
        low = os.path.basename(fpath).lower()
        lines = parse_compose_lines(fpath)
        full_text = "\n".join(t for _, t in lines)

        # 1. Image version pinning & CVE-2026-71236 check
        for ln, text in lines:
            m = re.search(r"image:\s*['\"]?([^\s'\"]*grocy[^\s'\"]*)['\"]?", text, re.I)
            if m:
                img = m.group(1)
                if ":latest" in img or ":" not in img:
                    findings.append(Finding(
                        "GRC-001", "HIGH", "Unpinned Grocy container image tag",
                        rel, ln, img,
                        "Pin Grocy image to an explicit patched release >= 4.5.1 (or verified SHA256 digest).",
                        cve="CVE-2026-71236", cwe="CWE-79",
                    ))
                else:
                    ver = parse_semver(img.split(":", 1)[1])
                    if ver and ver < FIXED_GROCY:
                        findings.append(Finding(
                            "GRC-002", "CRITICAL", "Grocy version vulnerable to API double-decode Stored XSS (CVE-2026-71236)",
                            rel, ln, img,
                            "Upgrade Grocy to >= 4.5.1 where API request-body HTMLPurifier double-decode bypass is patched.",
                            cve="CVE-2026-71236", cwe="CWE-79",
                        ))

            # 2. Exposed ports without loopback binding
            if re.search(r"^\s*-\s*['\"]?(?:0\.0\.0\.0:)?\d+:80\b", text):
                findings.append(Finding(
                    "GRC-003", "HIGH", "Grocy HTTP port bound to all interfaces without TLS reverse proxy",
                    rel, ln, text.strip(),
                    "Bind container port to 127.0.0.1:9283:80 behind a TLS-terminating reverse proxy with CSP headers.",
                    cwe="CWE-319",
                ))

        # 3. config.php / .env security checks
        for ln, k, v in parse_env_file(fpath):
            ku = k.upper()
            if ku in ("GROCY_MODE", "MODE") and v.lower() in ("dev", "demo", "prerelease"):
                findings.append(Finding(
                    "GRC-004", "HIGH", "Grocy running in non-production MODE (dev/demo)",
                    rel, ln, f"{k}={v}",
                    "Set GROCY_MODE=production to disable debug endpoints and demo authentication shortcuts.",
                    cwe="CWE-489",
                ))
            if ku in ("GROCY_DISABLE_AUTH", "DISABLE_AUTH") and v.lower() in ("1", "true", "yes"):
                findings.append(Finding(
                    "GRC-005", "CRITICAL", "Grocy authentication completely disabled",
                    rel, ln, f"{k}={v}",
                    "Set GROCY_DISABLE_AUTH=false and enforce authenticated API keys for all /api/* access.",
                    cwe="CWE-306",
                ))

        # 4. PHP config.php patterns
        if low.endswith(".php"):
            for ln, text in lines:
                if re.search(r"Setting\(['\"]DISABLE_AUTH['\"]\s*,\s*true\)", text, re.I):
                    findings.append(Finding(
                        "GRC-005", "CRITICAL", "Grocy PHP config disables authentication",
                        rel, ln, text.strip(),
                        "Change Setting('DISABLE_AUTH', false) in data/config.php.",
                        cwe="CWE-306",
                    ))
                if re.search(r"Setting\(['\"]MODE['\"]\s*,\s*['\"]dev['\"]\)", text, re.I):
                    findings.append(Finding(
                        "GRC-004", "HIGH", "Grocy PHP config enables dev mode",
                        rel, ln, text.strip(),
                        "Change Setting('MODE', 'production') in data/config.php.",
                        cwe="CWE-489",
                    ))

        # 5. Reverse proxy CSP check (mitigates Stored XSS impact from CVE-2026-71236)
        if low.endswith(".conf") or "caddyfile" in low:
            if "proxy_pass" in full_text or "reverse_proxy" in full_text:
                if "content-security-policy" not in full_text.lower():
                    findings.append(Finding(
                        "GRC-006", "MEDIUM", "Reverse proxy missing Content-Security-Policy header for Grocy",
                        rel, 1, "No Content-Security-Policy directive found",
                        "Add a strict Content-Security-Policy header (script-src 'self') to limit Stored XSS blast radius.",
                        cve="CVE-2026-71236", cwe="CWE-79",
                    ))
    return findings
