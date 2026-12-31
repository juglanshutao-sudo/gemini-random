"""Calibre-Web & Calibre-Web-Automated offline security auditor (CVE-2026-162114 / CVE-2026-7713)."""
from __future__ import annotations
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, compose_files_in, extract_compose_services,
    extract_service_env, extract_image_tag, parse_semver, is_weak_secret, is_port_public,
)


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_map = parse_env_file(target / ".env")
    for cpath in compose_files_in(target):
        svcs, lmap = extract_compose_services(cpath)
        cname = cpath.name
        for sname, svc in svcs.items():
            if not isinstance(svc, dict):
                continue
            image = str(svc.get("image", ""))
            if "calibre-web" not in (image + sname).lower():
                continue
            s_env = extract_service_env(svc, env_map)
            line = lmap.get(f"{sname}.image", lmap.get(sname, 1))
            tag = extract_image_tag(image)
            sv = parse_semver(tag) if tag else None
            is_cwa = "automated" in image.lower() or "crocodilestick" in image.lower()
            if is_cwa:
                if not sv or (sv[0], sv[1], sv[2]) <= (4, 0, 6):
                    findings.append(Finding(
                        "CW-001", "high",
                        "Vulnerable Calibre-Web-Automated image (<= 4.0.6, CVE-2026-7713 Kobo auth token improper authz)",
                        cname, line, f"image={image}",
                        "Upgrade Calibre-Web-Automated to >= 4.0.7 and pin an explicit tag.",
                        "CVE-2026-7713",
                    ))
            else:
                if not sv or (sv[0], sv[1], sv[2]) < (0, 6, 28):
                    findings.append(Finding(
                        "CW-001", "high",
                        "Vulnerable or unpinned Calibre-Web image (< 0.6.28, CVE-2026-162114 shelf sort missing authz)",
                        cname, line, f"image={image}",
                        "Upgrade Calibre-Web to >= 0.6.28 and pin an explicit tag.",
                        "CVE-2026-162114",
                    ))
            if s_env.get("CALIBRE_WEB_ALLOW_ANON", "").lower() in ("true", "1") or s_env.get("ALLOW_ANONYMOUS_BROWSE", "").lower() in ("true", "1"):
                findings.append(Finding(
                    "CW-002", "high", "Anonymous browse enabled on Calibre-Web (expands shelf authz attack surface)",
                    cname, lmap.get(f"{sname}.environment", line), "anonymous browse enabled",
                    "Disable anonymous browsing and require authenticated accounts.",
                    "CVE-2026-162114",
                ))
            if s_env.get("CALIBRE_WEB_ENABLE_REGISTRATION", "").lower() in ("true", "1"):
                findings.append(Finding(
                    "CW-003", "medium", "Public self-registration enabled",
                    cname, lmap.get(f"{sname}.environment", line), "CALIBRE_WEB_ENABLE_REGISTRATION=true",
                    "Disable public self-registration for private libraries.",
                ))
            if "FLASK_SECRET_KEY_FILE" not in s_env and "FLASK_SECRET_KEY" in s_env and is_weak_secret(s_env.get("FLASK_SECRET_KEY", ""), min_len=24):
                findings.append(Finding(
                    "CW-004", "critical", "Weak FLASK_SECRET_KEY configured",
                    cname, lmap.get(f"{sname}.environment", line), "FLASK_SECRET_KEY weak",
                    "Generate a 32+ byte random FLASK_SECRET_KEY.",
                ))
            if s_env.get("CALIBRE_WEB_DEBUG", "").lower() in ("true", "1"):
                findings.append(Finding(
                    "CW-005", "high", "Debug mode enabled in Calibre-Web",
                    cname, lmap.get(f"{sname}.environment", line), "CALIBRE_WEB_DEBUG=true",
                    "Disable debug mode in production.",
                ))
            for p in (svc.get("ports") or []):
                if is_port_public(p, env_map):
                    findings.append(Finding(
                        "CW-006", "medium", "Calibre-Web port 8083 exposed on 0.0.0.0",
                        cname, lmap.get(f"{sname}.ports", line), f"port={p}",
                        "Bind port 8083 to 127.0.0.1 behind a TLS reverse proxy.",
                    ))
    return findings
