"""changedetection.io offline security rules (V2 hardened, CVE-2026-71204 & CVE-2026-27645)."""
from __future__ import annotations
import json
import os
import re
from typing import Dict, List, Tuple
from .engine import Finding, collect_target_files, parse_compose_lines, parse_env_entries, parse_image_ref, parse_semver, version_tuple

FIXED_CDIO = version_tuple(0, 53, 7)


def audit_path(target: str) -> List[Finding]:
    findings: List[Finding] = []
    all_env: Dict[str, Tuple[str, int, str]] = {}

    for fpath in collect_target_files(target):
        rel = os.path.relpath(fpath, target) if os.path.isdir(target) else os.path.basename(fpath)
        low = os.path.basename(fpath).lower()

        if low.endswith((".yml", ".yaml")):
            for ln, text in parse_compose_lines(fpath):
                m = re.search(r"image:\s*['\"]?([^\s'\"]*changedetection(?:\.io)?[^\s'\"]*)['\"]?", text, re.I)
                if m:
                    img = m.group(1)
                    _, tag, digest = parse_image_ref(img)
                    if tag is None and digest:
                        findings.append(Finding(
                            "CDIO-001", "INFO", "changedetection.io image pinned by digest only (verify version >= 0.53.7)",
                            rel, ln, img,
                            "Include explicit version tag alongside digest (e.g., changedetection.io:0.53.7@sha256:...).",
                            cve="CVE-2026-27645", cwe="CWE-79",
                        ))
                    elif not tag or tag.lower() in ("latest", "stable"):
                        findings.append(Finding(
                            "CDIO-001", "HIGH", "Unpinned changedetection.io container image tag",
                            rel, ln, img,
                            "Pin ghcr.io/dgtlmoon/changedetection.io to >= 0.53.7.",
                            cve="CVE-2026-27645", cwe="CWE-79",
                        ))
                    else:
                        ver = parse_semver(tag)
                        if ver and ver < FIXED_CDIO:
                            findings.append(Finding(
                                "CDIO-002", "CRITICAL", "changedetection.io <= 0.53.6 vulnerable to RSS Reflected XSS & /settings auth-disable (CVE-2026-27645 / CVE-2026-71204)",
                                rel, ln, img,
                                "Upgrade changedetection.io to >= 0.53.7.",
                                cve="CVE-2026-27645", cwe="CWE-79",
                            ))
                if re.search(r"^\s*-\s*['\"]?(?:0\.0\.0\.0:|\[::\]:)?\d+:5000(?:/tcp)?['\"]?$", text):
                    findings.append(Finding(
                        "CDIO-003", "HIGH", "changedetection.io port 5000 exposed on all interfaces",
                        rel, ln, text.strip(),
                        "Bind to 127.0.0.1:5000:5000 behind an authenticated TLS reverse proxy.",
                        cwe="CWE-284",
                    ))

        for ln, k, v in parse_env_entries(fpath):
            ku = k.upper()
            all_env[ku] = (rel, ln, v)
            if ku == "ALLOW_FILE_URI" and v.lower() in ("true", "1", "yes"):
                findings.append(Finding(
                    "CDIO-004", "CRITICAL", "ALLOW_FILE_URI enabled (local file read via file:// watches)",
                    rel, ln, f"{k}={v}",
                    "Set ALLOW_FILE_URI=false to prevent arbitrary local filesystem reads.",
                    cwe="CWE-73",
                ))

        if low.endswith(".json"):
            try:
                with open(fpath, "r", encoding="utf-8") as jf:
                    data = json.load(jf)
            except Exception:
                data = {}
            if isinstance(data, dict) and isinstance(data.get("settings"), dict):
                app_cfg = data["settings"].get("application", {})
                if isinstance(app_cfg, dict):
                    if app_cfg.get("api_access_token_enabled") is not True:
                        findings.append(Finding(
                            "CDIO-006", "CRITICAL", "api_access_token_enabled is false or unset (CVE-2026-71204 blind-merge auth bypass state)",
                            rel, 1, f"settings.application.api_access_token_enabled={app_cfg.get('api_access_token_enabled')!r}",
                            "Set api_access_token_enabled=true and rotate api_access_token immediately.",
                            cve="CVE-2026-71204", cwe="CWE-306",
                        ))
                    pwd = str(app_cfg.get("password") or "").strip()
                    if not pwd:
                        findings.append(Finding(
                            "CDIO-007", "HIGH", "Web UI password not configured in url-watches.json",
                            rel, 1, "settings.application.password is empty/whitespace",
                            "Configure a strong UI password or enforce SSO/OIDC at the reverse proxy.",
                            cwe="CWE-306",
                        ))
                    rss_tok = str(app_cfg.get("rss_access_token") or "").strip()
                    if not rss_tok or len(rss_tok) < 20:
                        findings.append(Finding(
                            "CDIO-008", "HIGH", "Missing or short RSS access token (CVE-2026-27645)",
                            rel, 1, f"rss_access_token length={len(rss_tok)}",
                            "Set rss_access_token to a 32+ hex character secret and restrict /rss endpoints.",
                            cve="CVE-2026-27645", cwe="CWE-330",
                        ))

    if "USE_X_SETTINGS" in all_env and all_env["USE_X_SETTINGS"][2].lower() in ("1", "true", "yes"):
        if "BASE_URL" not in all_env or not all_env["BASE_URL"][2].strip():
            rel_u, ln_u, val_u = all_env["USE_X_SETTINGS"]
            findings.append(Finding(
                "CDIO-005", "MEDIUM", "USE_X_SETTINGS enabled without explicit BASE_URL",
                rel_u, ln_u, f"USE_X_SETTINGS={val_u}",
                "Set an explicit BASE_URL and ensure proxy strips untrusted X-Forwarded-* headers.",
                cwe="CWE-290",
            ))
    return findings
