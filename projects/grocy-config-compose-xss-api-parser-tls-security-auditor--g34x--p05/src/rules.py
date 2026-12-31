"""Grocy offline deployment & configuration security rules (V2 hardened, CVE-2026-71236)."""
from __future__ import annotations
import os
import re
from typing import List
from .engine import Finding, collect_target_files, parse_compose_lines, parse_env_entries, parse_image_ref, parse_semver, version_tuple

FIXED_GROCY = version_tuple(4, 5, 1)


def audit_path(target: str) -> List[Finding]:
    findings: List[Finding] = []
    for fpath in collect_target_files(target):
        rel = os.path.relpath(fpath, target) if os.path.isdir(target) else os.path.basename(fpath)
        low = os.path.basename(fpath).lower()
        lines = parse_compose_lines(fpath)
        active_text = "\n".join(t for _, t in lines)

        if low.endswith((".yml", ".yaml")):
            for ln, text in lines:
                m = re.search(r"image:\s*['\"]?([^\s'\"]*grocy[^\s'\"]*)['\"]?", text, re.I)
                if m:
                    img = m.group(1)
                    _, tag, digest = parse_image_ref(img)
                    if tag is None and digest:
                        findings.append(Finding(
                            "GRC-001", "INFO", "Grocy image pinned by digest only (verify version >= 4.5.1)",
                            rel, ln, img,
                            "Include explicit version tag alongside digest (e.g., grocy:4.5.1@sha256:...).",
                            cve="CVE-2026-71236", cwe="CWE-79",
                        ))
                    elif not tag or tag.lower() in ("latest", "stable"):
                        findings.append(Finding(
                            "GRC-001", "HIGH", "Unpinned Grocy container image tag",
                            rel, ln, img,
                            "Pin Grocy image to an explicit patched release >= 4.5.1.",
                            cve="CVE-2026-71236", cwe="CWE-79",
                        ))
                    else:
                        ver = parse_semver(tag)
                        if ver and ver < FIXED_GROCY:
                            findings.append(Finding(
                                "GRC-002", "CRITICAL", "Grocy version vulnerable to API double-decode Stored XSS (CVE-2026-71236)",
                                rel, ln, img,
                                "Upgrade Grocy to >= 4.5.1 where API request-body HTMLPurifier double-decode bypass is patched.",
                                cve="CVE-2026-71236", cwe="CWE-79",
                            ))

                # Catch IPv4 wildcard, unprefixed, and IPv6 [::]: bindings
                if re.search(r"^\s*-\s*['\"]?(?:0\.0\.0\.0:|\[::\]:)?\d+:80(?:/tcp)?['\"]?$", text):
                    findings.append(Finding(
                        "GRC-003", "HIGH", "Grocy HTTP port bound to all interfaces without TLS reverse proxy",
                        rel, ln, text.strip(),
                        "Bind container port to 127.0.0.1:9283:80 behind a TLS-terminating reverse proxy with CSP headers.",
                        cwe="CWE-319",
                    ))

        for ln, k, v in parse_env_entries(fpath):
            ku = k.upper()
            if ku in ("GROCY_MODE", "MODE") and v.lower() in ("dev", "demo", "prerelease"):
                findings.append(Finding(
                    "GRC-004", "HIGH", "Grocy running in non-production MODE (dev/demo/prerelease)",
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

        if low.endswith(".php"):
            for ln, text in lines:
                if text.lstrip().startswith("//"):
                    continue
                if re.search(r"Setting\(\s*['\"]DISABLE_AUTH['\"]\s*,\s*true\s*\)", text, re.I):
                    findings.append(Finding(
                        "GRC-005", "CRITICAL", "Grocy PHP config disables authentication",
                        rel, ln, text.strip(),
                        "Change Setting('DISABLE_AUTH', false) in data/config.php.",
                        cwe="CWE-306",
                    ))
                if re.search(r"Setting\(\s*['\"]MODE['\"]\s*,\s*['\"](?:dev|demo|prerelease)['\"]\s*\)", text, re.I):
                    findings.append(Finding(
                        "GRC-004", "HIGH", "Grocy PHP config enables non-production mode",
                        rel, ln, text.strip(),
                        "Change Setting('MODE', 'production') in data/config.php.",
                        cwe="CWE-489",
                    ))

        if low.endswith(".conf") or "caddyfile" in low:
            if "proxy_pass" in active_text or "reverse_proxy" in active_text:
                if "content-security-policy" not in active_text.lower():
                    findings.append(Finding(
                        "GRC-006", "MEDIUM", "Reverse proxy missing Content-Security-Policy header for Grocy",
                        rel, 1, "No active Content-Security-Policy directive found",
                        "Add a strict Content-Security-Policy header (script-src 'self') to limit Stored XSS blast radius.",
                        cve="CVE-2026-71236", cwe="CWE-79",
                    ))
    return findings
