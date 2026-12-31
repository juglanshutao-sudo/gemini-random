"""ownCloud Server offline security auditor (CVE-2026-84473 / GHSA-394x-x23m-q4f9)."""
from __future__ import annotations
import re
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, extract_compose_services, extract_service_env,
    resolve_var, parse_semver, is_weak_secret, is_port_public,
)


def _is_vulnerable_owncloud(image: str) -> bool:
    if ":" not in image:
        return True
    tag = image.rsplit(":", 1)[1].split("@", 1)[0].strip().lower()
    if tag in ("latest", "10", "10.16"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return False
    maj, min_, pat, _ = sv
    return (maj, min_, pat) <= (10, 16, 3)


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_raw = parse_env_file(target / ".env")
    env_flat = {k: v for k, (v, _) in env_raw.items()}

    for cname in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
        cpath = target / cname
        if not cpath.is_file():
            continue
        services, lmap = extract_compose_services(cpath)
        for sname, svc in services.items():
            if not isinstance(svc, dict):
                continue
            line = lmap.get(sname, 1)
            img = resolve_var(str(svc.get("image", "")), env_flat)
            s_env = {**env_flat, **extract_service_env(svc, target)}
            if "owncloud" in img.lower():
                if _is_vulnerable_owncloud(img):
                    findings.append(Finding(
                        "OWNCLOUD-001", "critical",
                        "Vulnerable ownCloud Server image (<= 10.16.3, CVE-2026-84473 WebDAV brute-force/auth bypass)",
                        cname, line, f"image={img}",
                        "Upgrade ownCloud Server past 10.16.3 and enforce external WebDAV rate limiting.",
                        "CVE-2026-84473",
                    ))
                if is_weak_secret(s_env.get("OWNCLOUD_ADMIN_PASSWORD", ""), min_len=12):
                    findings.append(Finding(
                        "OWNCLOUD-002", "critical", "Weak or default OWNCLOUD_ADMIN_PASSWORD",
                        cname, line, "OWNCLOUD_ADMIN_PASSWORD weak/default",
                        "Set a strong random admin password (>= 12 chars).",
                    ))
                if "*" in s_env.get("OWNCLOUD_TRUSTED_DOMAINS", ""):
                    findings.append(Finding(
                        "OWNCLOUD-003", "high", "Wildcard OWNCLOUD_TRUSTED_DOMAINS=*",
                        cname, line, f"OWNCLOUD_TRUSTED_DOMAINS={s_env.get('OWNCLOUD_TRUSTED_DOMAINS')}",
                        "List explicit FQDNs in OWNCLOUD_TRUSTED_DOMAINS.",
                    ))
                if s_env.get("OWNCLOUD_OVERWRITE_PROTOCOL", "").lower() == "http":
                    findings.append(Finding(
                        "OWNCLOUD-004", "high", "OWNCLOUD_OVERWRITE_PROTOCOL forced to http",
                        cname, line, "OWNCLOUD_OVERWRITE_PROTOCOL=http",
                        "Set OWNCLOUD_OVERWRITE_PROTOCOL=https.",
                    ))
                if s_env.get("OWNCLOUD_DEBUG", "").lower() in ("true", "1"):
                    findings.append(Finding(
                        "OWNCLOUD-005", "medium", "OWNCLOUD_DEBUG enabled",
                        cname, line, "OWNCLOUD_DEBUG=true",
                        "Disable OWNCLOUD_DEBUG in production.",
                    ))
                for p in (svc.get("ports") or []):
                    if is_port_public(p):
                        findings.append(Finding(
                            "OWNCLOUD-006", "medium", "ownCloud HTTP port exposed on 0.0.0.0",
                            cname, line, f"port={p}",
                            "Bind ownCloud to 127.0.0.1 behind a rate-limited TLS reverse proxy.",
                        ))

    cfg_php = target / "config.php"
    if cfg_php.is_file():
        txt = cfg_php.read_text(encoding="utf-8", errors="replace")
        if re.search(r"['\"]auth\.bruteforce\.protection\.enabled['\"]\s*=>\s*false", txt, re.I):
            findings.append(Finding(
                "OWNCLOUD-007", "critical", "Brute-force protection explicitly disabled in config.php",
                "config.php", 1, "auth.bruteforce.protection.enabled => false",
                "Enable auth.bruteforce.protection.enabled => true and rate-limit WebDAV.",
                "CVE-2026-84473",
            ))
    return findings
