"""Apprise API offline security auditor (CVE-2026-59180 / GHSA-856c-92hv-3vxx)."""
from __future__ import annotations
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, compose_files_in, extract_compose_services,
    extract_service_env, extract_image_tag, parse_semver, is_port_public,
)


def _is_vuln_apprise(image: str) -> bool:
    tag = extract_image_tag(image)
    if tag is None or tag in ("latest", "stable"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return True
    return (sv[0], sv[1], sv[2]) <= (1, 10, 0)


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
            if "apprise" not in (image + sname).lower():
                continue
            s_env = extract_service_env(svc, env_map)
            line = lmap.get(f"{sname}.image", lmap.get(sname, 1))
            if image and _is_vuln_apprise(image):
                findings.append(Finding(
                    "APPR-001", "high",
                    "Vulnerable Apprise image (<= v1.10.0, CVE-2026-59180 cross-origin redirect auth header leak)",
                    cname, line, f"image={image}",
                    "Upgrade Apprise / Apprise API to >= v1.11.0 and pin an explicit version tag.",
                    "CVE-2026-59180",
                ))
            if s_env.get("APPRISE_STATELESS_URLS", "").strip() and "http://" in s_env.get("APPRISE_STATELESS_URLS", "").lower():
                findings.append(Finding(
                    "APPR-002", "high",
                    "Plaintext http:// notification webhook in APPRISE_STATELESS_URLS (credential & redirect risk)",
                    cname, lmap.get(f"{sname}.environment", line), "http:// in APPRISE_STATELESS_URLS",
                    "Use https:// notification endpoints to prevent plaintext credential & redirect leaks.",
                    "CVE-2026-59180",
                ))
            if s_env.get("APPRISE_CONFIG_LOCK", "").lower() in ("no", "false", "0") and s_env.get("APPRISE_STATEFUL_MODE", "").lower() != "disabled":
                findings.append(Finding(
                    "APPR-003", "high",
                    "Stateful config unlocked (unauthenticated users can modify stored notification URLs)",
                    cname, lmap.get(f"{sname}.environment", line), "APPRISE_CONFIG_LOCK=no",
                    "Set APPRISE_CONFIG_LOCK=yes or APPRISE_STATEFUL_MODE=disabled.",
                ))
            if s_env.get("APPRISE_RECURSION_MAX", "").isdigit() and int(s_env["APPRISE_RECURSION_MAX"]) > 3:
                findings.append(Finding(
                    "APPR-004", "medium", "High APPRISE_RECURSION_MAX enables SSRF/redirect chaining",
                    cname, lmap.get(f"{sname}.environment", line), f"APPRISE_RECURSION_MAX={s_env['APPRISE_RECURSION_MAX']}",
                    "Keep APPRISE_RECURSION_MAX <= 1.",
                ))
            if s_env.get("APPRISE_DEBUG", "").lower() in ("yes", "true", "1"):
                findings.append(Finding(
                    "APPR-005", "medium", "APPRISE_DEBUG enabled in production",
                    cname, lmap.get(f"{sname}.environment", line), "APPRISE_DEBUG=yes",
                    "Disable APPRISE_DEBUG to avoid leaking notification secrets in logs.",
                ))
            for p in (svc.get("ports") or []):
                if is_port_public(p, env_map):
                    findings.append(Finding(
                        "APPR-006", "high", "Apprise API port 8000 exposed on 0.0.0.0 without reverse-proxy auth",
                        cname, lmap.get(f"{sname}.ports", line), f"port={p}",
                        "Bind port 8000 to 127.0.0.1 behind an authenticated TLS reverse proxy.",
                    ))
    return findings
