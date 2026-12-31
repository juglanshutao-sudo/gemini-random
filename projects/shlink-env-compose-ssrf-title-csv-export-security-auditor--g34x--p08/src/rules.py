"""Shlink URL shortener offline security rules (V2 hardened, CVE-2026-50887 SSRF & CVE-2026-18738 CSV)."""
from __future__ import annotations
import os
import re
from typing import List
from .engine import Finding, collect_target_files, is_weak_secret, parse_compose_lines, parse_env_entries, parse_image_ref, parse_semver, version_tuple

FIXED_SSRF = version_tuple(5, 0, 2)
FIXED_CSV = version_tuple(5, 1, 6)


def audit_path(target: str) -> List[Finding]:
    findings: List[Finding] = []
    for fpath in collect_target_files(target):
        rel = os.path.relpath(fpath, target) if os.path.isdir(target) else os.path.basename(fpath)
        low = os.path.basename(fpath).lower()
        if low.endswith((".yml", ".yaml")):
            for ln, text in parse_compose_lines(fpath):
                m = re.search(r"image:\s*['\"]?([^\s'\"]*shlinkio/shlink[^\s'\"]*)['\"]?", text, re.I)
                if m:
                    img = m.group(1)
                    _, tag, digest = parse_image_ref(img)
                    if tag is None and digest:
                        findings.append(Finding(
                            "SHL-001", "INFO", "Shlink image pinned by digest only (verify version >= 5.1.6)",
                            rel, ln, img,
                            "Include explicit version tag alongside digest (e.g., shlinkio/shlink:5.1.6@sha256:...).",
                            cve="CVE-2026-50887", cwe="CWE-918",
                        ))
                    elif not tag or tag.lower() in ("latest", "stable"):
                        findings.append(Finding(
                            "SHL-001", "HIGH", "Unpinned Shlink container image tag",
                            rel, ln, img,
                            "Pin shlinkio/shlink to an explicit patched release >= 5.1.6.",
                            cve="CVE-2026-50887", cwe="CWE-918",
                        ))
                    else:
                        ver = parse_semver(tag)
                        if ver:
                            if ver < FIXED_SSRF:
                                findings.append(Finding(
                                    "SHL-002", "CRITICAL", "Shlink <= 5.0.1 vulnerable to title-resolution SSRF (CVE-2026-50887)",
                                    rel, ln, img,
                                    "Upgrade Shlink to >= 5.1.6 and disable AUTO_RESOLVE_TITLES for untrusted URLs.",
                                    cve="CVE-2026-50887", cwe="CWE-918",
                                ))
                            if version_tuple(5, 0, 0) <= ver < FIXED_CSV:
                                findings.append(Finding(
                                    "SHL-008", "HIGH", "Shlink 5.0.0-5.1.5 vulnerable to CSV formula injection in visit exports (CVE-2026-18738)",
                                    rel, ln, img,
                                    "Upgrade Shlink to >= 5.1.6 to sanitize formula-prefixed cells in visit CSV exports.",
                                    cve="CVE-2026-18738", cwe="CWE-1236",
                                ))
                if re.search(r"network_mode:\s*['\"]?host['\"]?", text, re.I):
                    findings.append(Finding(
                        "SHL-003", "CRITICAL", "Shlink container uses host networking (amplifies SSRF to localhost/IMDS)",
                        rel, ln, text.strip(),
                        "Use an isolated Docker bridge network with egress firewall rules blocking RFC1918 and 169.254.169.254.",
                        cve="CVE-2026-50887", cwe="CWE-918",
                    ))

        for ln, k, v in parse_env_entries(fpath):
            ku = k.upper()
            if ku == "AUTO_RESOLVE_TITLES" and v.lower() in ("true", "1", "yes"):
                findings.append(Finding(
                    "SHL-004", "HIGH", "AUTO_RESOLVE_TITLES enabled (SSRF attack surface for CVE-2026-50887)",
                    rel, ln, f"{k}={v}",
                    "Set AUTO_RESOLVE_TITLES=false or isolate outbound HTTP egress through an SSRF-filtering proxy.",
                    cve="CVE-2026-50887", cwe="CWE-918",
                ))
            if ku == "IS_HTTPS_ENABLED" and v.lower() in ("false", "0", "no"):
                findings.append(Finding(
                    "SHL-005", "MEDIUM", "IS_HTTPS_ENABLED=false serves short links over HTTP",
                    rel, ln, f"{k}={v}",
                    "Set IS_HTTPS_ENABLED=true behind a TLS reverse proxy.",
                    cwe="CWE-319",
                ))
            if ku == "INITIAL_API_KEY" and is_weak_secret(v, 24):
                findings.append(Finding(
                    "SHL-006", "CRITICAL", "Weak or placeholder INITIAL_API_KEY",
                    rel, ln, f"{k}=<redacted len={len(v)}>",
                    "Use a 32+ character random API key and avoid committing INITIAL_API_KEY to VCS.",
                    cwe="CWE-798",
                ))
            if ku == "ANONYMIZE_REMOTE_ADDR" and v.lower() in ("false", "0", "no"):
                findings.append(Finding(
                    "SHL-007", "LOW", "Visitor IP anonymization disabled",
                    rel, ln, f"{k}={v}",
                    "Set ANONYMIZE_REMOTE_ADDR=true to reduce PII exposure in visit exports.",
                    cwe="CWE-359",
                ))
    return findings
