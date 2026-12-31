"""OpenClaw / Clawdbot Docker Sandbox offline security auditor (CVE-2026-24763 / GHSA-mc68-q9jw-2h3v)."""
from __future__ import annotations
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, compose_files_in, extract_compose_services,
    extract_service_env, extract_image_tag, parse_semver, is_weak_secret, is_port_public,
)


def _is_vuln_openclaw(image: str) -> bool:
    tag = extract_image_tag(image)
    if tag is None or tag in ("latest", "main", "edge"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return True
    return (sv[0], sv[1], sv[2]) < (2026, 1, 29)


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
            if not any(k in (image + sname).lower() for k in ("openclaw", "clawdbot")):
                continue
            s_env = extract_service_env(svc, env_map)
            line = lmap.get(f"{sname}.image", lmap.get(sname, 1))
            if image and _is_vuln_openclaw(image):
                findings.append(Finding(
                    "OCLAW-001", "high",
                    "Vulnerable OpenClaw image (< v2026.1.29, CVE-2026-24763 PATH command injection)",
                    cname, line, f"image={image}",
                    "Upgrade OpenClaw to >= v2026.1.29 and pin an explicit release tag.",
                    "CVE-2026-24763",
                ))
            if svc.get("privileged") is True:
                findings.append(Finding(
                    "OCLAW-002", "critical",
                    "Privileged container amplifies CVE-2026-24763 sandbox escape risk",
                    cname, lmap.get(f"{sname}.privileged", line), "privileged: true",
                    "Disable privileged: true and drop unnecessary Linux capabilities.",
                    "CVE-2026-24763",
                ))
            for vol in (svc.get("volumes") or []):
                if "/var/run/docker.sock" in str(vol) and ":ro" not in str(vol):
                    findings.append(Finding(
                        "OCLAW-003", "critical",
                        "Writable Docker socket mounted into OpenClaw container",
                        cname, lmap.get(f"{sname}.volumes", line), f"volume={vol}",
                        "Isolate Docker access behind a restricted socket proxy instead of rw docker.sock.",
                        "CVE-2026-24763",
                    ))
            if s_env.get("OPENCLAW_SANDBOX_ALLOW_USER_ENV", "").lower() in ("true", "1") or s_env.get("OPENCLAW_ALLOW_PATH_OVERRIDE", "").lower() in ("true", "1"):
                findings.append(Finding(
                    "OCLAW-004", "high",
                    "User-controlled PATH/env passthrough enabled in Docker sandbox",
                    cname, lmap.get(f"{sname}.environment", line), "unsafe env passthrough enabled",
                    "Strip PATH and dangerous environment overrides before container execution.",
                    "CVE-2026-24763",
                ))
            if "OPENCLAW_GATEWAY_TOKEN_FILE" not in s_env and is_weak_secret(s_env.get("OPENCLAW_GATEWAY_TOKEN", ""), min_len=24):
                findings.append(Finding(
                    "OCLAW-005", "high", "Weak or missing OPENCLAW_GATEWAY_TOKEN",
                    cname, lmap.get(f"{sname}.environment", line), "OPENCLAW_GATEWAY_TOKEN weak/missing",
                    "Configure a 32+ char random gateway token.",
                ))
            for p in (svc.get("ports") or []):
                if is_port_public(p, env_map):
                    findings.append(Finding(
                        "OCLAW-006", "medium", "OpenClaw gateway port exposed on 0.0.0.0",
                        cname, lmap.get(f"{sname}.ports", line), f"port={p}",
                        "Bind gateway port to 127.0.0.1 behind an authenticated TLS reverse proxy.",
                    ))
    return findings
