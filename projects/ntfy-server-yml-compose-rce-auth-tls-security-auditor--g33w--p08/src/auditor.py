"""ntfy self-hosted push server offline security auditor (CVE-2026-39087 / GHSA-pqhx-w72w-m393)."""
from __future__ import annotations
from pathlib import Path
from typing import List
import yaml
from .engine import (
    Finding, parse_env_file, compose_files_in, extract_compose_services,
    extract_service_env, extract_image_tag, parse_semver, is_port_public,
)


def _is_vuln_ntfy(image: str) -> bool:
    tag = extract_image_tag(image)
    if tag is None or tag in ("latest", "stable"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return True
    return (sv[0], sv[1], sv[2]) < (2, 22, 0)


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
            if "ntfy" not in (image + sname).lower():
                continue
            s_env = extract_service_env(svc, env_map)
            line = lmap.get(f"{sname}.image", lmap.get(sname, 1))
            if image and _is_vuln_ntfy(image):
                findings.append(Finding(
                    "NTFY-001", "critical",
                    "Vulnerable ntfy image (< v2.22.0, CVE-2026-39087 parseActions RCE)",
                    cname, line, f"image={image}",
                    "Upgrade binwiederhier/ntfy to >= v2.22.0 and pin an explicit tag.",
                    "CVE-2026-39087",
                ))
            if s_env.get("NTFY_AUTH_DEFAULT_ACCESS", "").lower() in ("read-write", "write-only"):
                findings.append(Finding(
                    "NTFY-002", "critical",
                    "NTFY_AUTH_DEFAULT_ACCESS allows unauthenticated publishing (amplifies CVE-2026-39087)",
                    cname, lmap.get(f"{sname}.environment", line),
                    f"NTFY_AUTH_DEFAULT_ACCESS={s_env.get('NTFY_AUTH_DEFAULT_ACCESS')}",
                    "Set NTFY_AUTH_DEFAULT_ACCESS=deny-all and configure NTFY_AUTH_FILE.",
                    "CVE-2026-39087",
                ))
            if s_env.get("NTFY_ENABLE_SIGNUP", "").lower() in ("true", "1"):
                findings.append(Finding(
                    "NTFY-003", "high", "Public user signup enabled on ntfy server",
                    cname, lmap.get(f"{sname}.environment", line), "NTFY_ENABLE_SIGNUP=true",
                    "Set NTFY_ENABLE_SIGNUP=false for private push servers.",
                ))
            if s_env.get("NTFY_BASE_URL", "").lower().startswith("http://"):
                findings.append(Finding(
                    "NTFY-004", "high", "Plaintext http:// NTFY_BASE_URL configured",
                    cname, lmap.get(f"{sname}.environment", line), f"NTFY_BASE_URL={s_env.get('NTFY_BASE_URL')}",
                    "Serve ntfy exclusively over https://.",
                ))
            for p in (svc.get("ports") or []):
                if is_port_public(p, env_map):
                    findings.append(Finding(
                        "NTFY-005", "medium", "ntfy HTTP port exposed directly on 0.0.0.0",
                        cname, lmap.get(f"{sname}.ports", line), f"port={p}",
                        "Bind ntfy to 127.0.0.1 behind a TLS reverse proxy with behind-proxy: true.",
                    ))
    for cfg_name in ("server.yml", "server.yaml"):
        cfg_path = target / cfg_name
        if cfg_path.is_file():
            data = yaml.safe_load(cfg_path.read_text(encoding="utf-8", errors="replace")) or {}
            if isinstance(data, dict):
                if str(data.get("auth-default-access", "")).lower() in ("read-write", "write-only"):
                    findings.append(Finding(
                        "NTFY-002", "critical",
                        "auth-default-access permits unauthenticated writes in server.yml (CVE-2026-39087)",
                        cfg_name, 1, f"auth-default-access={data.get('auth-default-access')}",
                        "Set auth-default-access: deny-all in server.yml.",
                        "CVE-2026-39087",
                    ))
                if data.get("enable-signup") is True:
                    findings.append(Finding(
                        "NTFY-003", "high", "enable-signup: true in server.yml",
                        cfg_name, 1, "enable-signup=true",
                        "Set enable-signup: false in server.yml.",
                    ))
                if str(data.get("base-url", "")).lower().startswith("http://"):
                    findings.append(Finding(
                        "NTFY-004", "high", "Plaintext http:// base-url in server.yml",
                        cfg_name, 1, f"base-url={data.get('base-url')}",
                        "Set base-url to https://...",
                    ))
    return findings
