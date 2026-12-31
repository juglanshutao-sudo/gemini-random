"""changedetection.io offline security rules (CVE-2026-71204 & CVE-2026-27645)."""
from __future__ import annotations
import json
import os
import re
from typing import List
from .engine import Finding, collect_target_files, parse_compose_lines, parse_env_file, parse_semver

FIXED_CDIO = (0, 53, 7)


def audit_path(target: str) -> List[Finding]:
    findings: List[Finding] = []
    for fpath in collect_target_files(target):
        rel = os.path.relpath(fpath, target) if os.path.isdir(target) else os.path.basename(fpath)
        low = os.path.basename(fpath).lower()
        lines = parse_compose_lines(fpath)

        for ln, text in lines:
            m = re.search(r"image:\s*['\"]?([^\s'\"]*changedetection\.io[^\s'\"]*)['\"]?", text, re.I)
            if m:
                img = m.group(1)
                if ":latest" in img or ":" not in img:
                    findings.append(Finding(
                        "CDIO-001", "HIGH", "Unpinned changedetection.io container image tag",
                        rel, ln, img,
                        "Pin ghcr.io/dgtlmoon/changedetection.io to >= 0.53.7.",
                        cve="CVE-2026-27645", cwe="CWE-79",
                    ))
                else:
                    ver = parse_semver(img.split(":", 1)[1])
                    if ver and ver < FIXED_CDIO:
                        findings.append(Finding(
                            "CDIO-002", "CRITICAL", "changedetection.io <= 0.53.6 vulnerable to RSS Reflected XSS & /settings auth-disable (CVE-2026-27645 / CVE-2026-71204)",
                            rel, ln, img,
                            "Upgrade changedetection.io to >= 0.53.7.",
                            cve="CVE-2026-27645", cwe="CWE-79",
                        ))
            if re.search(r"^\s*-\s*['\"]?(?:0\.0\.0\.0:)?\d+:5000\b", text):
                findings.append(Finding(
                    "CDIO-003", "HIGH", "changedetection.io port 5000 exposed on all interfaces",
                    rel, ln, text.strip(),
                    "Bind to 127.0.0.1:5000:5000 behind an authenticated TLS reverse proxy.",
                    cwe="CWE-284",
                ))

        for ln, k, v in parse_env_file(fpath):
            ku = k.upper()
            if ku == "ALLOW_FILE_URI" and v.lower() in ("true", "1", "yes"):
                findings.append(Finding(
                    "CDIO-004", "CRITICAL", "ALLOW_FILE_URI enabled (local file read via file:// watches)",
                    rel, ln, f"{k}={v}",
                    "Set ALLOW_FILE_URI=false to prevent arbitrary local filesystem reads.",
                    cwe="CWE-73",
                ))
            if ku == "USE_X_SETTINGS" and v.lower() in ("1", "true") and "BASE_URL" not in open(fpath, encoding="utf-8", errors="replace").read():
                findings.append(Finding(
                    "CDIO-005", "MEDIUM", "USE_X_SETTINGS enabled without explicit BASE_URL",
                    rel, ln, f"{k}={v}",
                    "Set an explicit BASE_URL and ensure proxy strips untrusted X-Forwarded-* headers.",
                    cwe="CWE-290",
                ))

        # Inspect url-watches.json for CVE-2026-71204 (api_access_token_enabled silently disabled) & RSS token
        if low.endswith(".json"):
            try:
                data = json.loads(open(fpath, "r", encoding="utf-8").read())
            except Exception:
                data = {}
            if isinstance(data, dict) and "settings" in data and isinstance(data["settings"], dict):
                app_cfg = data["settings"].get("application", {})
                if isinstance(app_cfg, dict):
                    if app_cfg.get("api_access_token_enabled") is False:
                        findings.append(Finding(
                            "CDIO-006", "CRITICAL", "api_access_token_enabled is false (CVE-2026-71204 blind-merge auth bypass state)",
                            rel, 1, "settings.application.api_access_token_enabled=false",
                            "Set api_access_token_enabled=true and rotate api_access_token immediately.",
                            cve="CVE-2026-71204", cwe="CWE-306",
                        ))
                    if not app_cfg.get("password"):
                        findings.append(Finding(
                            "CDIO-007", "HIGH", "Web UI password not configured in url-watches.json",
                            rel, 1, "settings.application.password is empty",
                            "Configure a strong UI password or enforce SSO/OIDC at the reverse proxy.",
                            cwe="CWE-306",
                        ))
                    if app_cfg.get("rss_access_token") and len(str(app_cfg.get("rss_access_token"))) < 20:
                        findings.append(Finding(
                            "CDIO-008", "HIGH", "Short/predictable RSS access token (CVE-2026-27645)",
                            rel, 1, "rss_access_token length < 20",
                            "Rotate rss_access_token to a 32+ hex character secret and restrict /rss endpoints.",
                            cve="CVE-2026-27645", cwe="CWE-330",
                        ))
    return findings
