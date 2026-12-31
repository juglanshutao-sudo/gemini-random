"""Shlink URL shortener offline security rules (CVE-2026-50887 SSRF & CVE-2026-18738 CSV)."""
from __future__ import annotations
import os
import re
from typing import List
from .engine import Finding, collect_target_files, is_weak_secret, parse_compose_lines, parse_env_file, parse_semver

FIXED_SHLINK = (5, 1, 6)


def audit_path(target: str) -> List[Finding]:
    findings: List[Finding] = []
    for fpath in collect_target_files(target):
        rel = os.path.relpath(fpath, target) if os.path.isdir(target) else os.path.basename(fpath)
        lines = parse_compose_lines(fpath)
        for ln, text in lines:
            m = re.search(r"image:\s*['\"]?([^\s'\"]*shlinkio/shlink[^\s'\"]*)['\"]?", text, re.I)
            if m:
                img = m.group(1)
                if ":latest" in img or ":stable" in img or ":" not in img:
                    findings.append(Finding(
                        "SHL-001", "HIGH", "Unpinned Shlink container image tag",
                        rel, ln, img,
                        "Pin shlinkio/shlink to an explicit patched release >= 5.1.6.",
                        cve="CVE-2026-50887", cwe="CWE-918",
                    ))
                else:
                    ver = parse_semver(img.split(":", 1)[1])
                    if ver and ver < FIXED_SHLINK:
                        sev = "CRITICAL" if ver <= (5, 0, 1) else "HIGH"
                        findings.append(Finding(
                            "SHL-002", sev, "Shlink version affected by title-resolution SSRF (CVE-2026-50887) or CSV export formula injection (CVE-2026-18738)",
                            rel, ln, img,
                            "Upgrade Shlink to >= 5.1.6 and disable automatic title resolution if untrusted URLs are accepted.",
                            cve="CVE-2026-50887", cwe="CWE-918",
                        ))
            if re.search(r"network_mode:\s*host", text, re.I):
                findings.append(Finding(
                    "SHL-003", "CRITICAL", "Shlink container uses host networking (amplifies SSRF to localhost/IMDS)",
                    rel, ln, text.strip(),
                    "Use an isolated Docker bridge network with egress firewall rules blocking RFC1918 and 169.254.169.254.",
                    cve="CVE-2026-50887", cwe="CWE-918",
                ))

        for ln, k, v in parse_env_file(fpath):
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
