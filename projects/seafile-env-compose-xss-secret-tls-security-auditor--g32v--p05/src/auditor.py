"""Seafile Server offline security auditor (CVE-2026-30587 / GHSA-rqj3-x344-qvxc)."""
from __future__ import annotations
import re
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, extract_compose_services, extract_service_env,
    resolve_var, parse_semver, is_weak_secret, is_port_public,
)


def _is_vulnerable_seafile_version(image: str) -> bool:
    if ":" not in image:
        return True
    tag = image.rsplit(":", 1)[1].split("@", 1)[0].strip().lower()
    if tag in ("latest", "stable", "12.0-latest", "13.0-latest"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return False
    maj, min_, pat, suf = sv
    is_pro = "pro" in suf
    if maj < 12:
        return True
    if maj == 12 and min_ == 0:
        return (pat < 20) if is_pro else (pat <= 14)
    if maj == 13 and min_ == 0:
        return (pat < 17)
    return False


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_file = target / ".env"
    env_raw = parse_env_file(env_file)
    env_flat = {k: v for k, (v, _) in env_raw.items()}

    # 1. Check docker-compose.yml / compose.yaml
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

            if "seafile" in img.lower() or "seadoc" in img.lower():
                if _is_vulnerable_seafile_version(img):
                    findings.append(Finding(
                        "SEAFILE-001", "high",
                        "Vulnerable or unpinned Seafile Server image (CVE-2026-30587 Seadoc Stored XSS)",
                        cname, line, f"image={img}",
                        "Pin Seafile Server to >= 13.0.17, >= 13.0.17-pro, or >= 12.0.20-pro.",
                        "CVE-2026-30587",
                    ))
                if s_env.get("SEAFILE_SERVER_LETSENCRYPT", "").lower() in ("false", "0", "no"):
                    proto = s_env.get("SEAFILE_SERVER_PROTOCOL", "http").lower()
                    if proto != "https":
                        findings.append(Finding(
                            "SEAFILE-002", "high",
                            "Seafile TLS disabled (HTTP plaintext transport)",
                            cname, line, f"SEAFILE_SERVER_LETSENCRYPT=false, protocol={proto}",
                            "Enable TLS (SEAFILE_SERVER_LETSENCRYPT=true or HTTPS reverse proxy).",
                        ))
                if is_weak_secret(s_env.get("JWT_PRIVATE_KEY", ""), min_len=32):
                    findings.append(Finding(
                        "SEAFILE-003", "critical",
                        "Weak or missing JWT_PRIVATE_KEY for Seafile/Seadoc WebSocket auth",
                        cname, line, "JWT_PRIVATE_KEY missing or < 32 chars",
                        "Generate a 32+ byte random JWT_PRIVATE_KEY.",
                    ))
                if is_weak_secret(s_env.get("SEAFILE_ADMIN_PASSWORD", ""), min_len=12):
                    findings.append(Finding(
                        "SEAFILE-004", "high",
                        "Weak or default SEAFILE_ADMIN_PASSWORD",
                        cname, line, "SEAFILE_ADMIN_PASSWORD weak/default",
                        "Set a strong random admin password (>= 12 chars).",
                    ))
                if s_env.get("ENABLE_SEADOC", "").lower() in ("true", "1") and _is_vulnerable_seafile_version(img):
                    findings.append(Finding(
                        "SEAFILE-005", "high",
                        "Seadoc collaborative editor enabled on vulnerable Seafile build",
                        cname, line, f"ENABLE_SEADOC=true with image={img}",
                        "Upgrade Seafile/Seadoc to >= 13.0.17 or disable ENABLE_SEADOC until patched.",
                        "CVE-2026-30587",
                    ))
                for p in (svc.get("ports") or []):
                    if is_port_public(p) and any(x in str(p) for x in ("8082", "8000", "7070")):
                        findings.append(Finding(
                            "SEAFILE-006", "medium",
                            "Internal Seafile/Seadoc backend port exposed on 0.0.0.0",
                            cname, line, f"port={p}",
                            "Bind internal Seafile/Seadoc ports to 127.0.0.1 behind a TLS reverse proxy.",
                        ))

    # 2. Check seahub_settings.py
    sh = target / "seahub_settings.py"
    if sh.is_file():
        for idx, raw in enumerate(sh.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            if re.search(r"^\s*DEBUG\s*=\s*True", raw):
                findings.append(Finding(
                    "SEAFILE-007", "high", "Seahub DEBUG=True in production",
                    "seahub_settings.py", idx, raw.strip(),
                    "Set DEBUG = False in seahub_settings.py.",
                ))
            m = re.search(r"^\s*SECRET_KEY\s*=\s*['\"]([^'\"]*)['\"]", raw)
            if m and is_weak_secret(m.group(1), min_len=32):
                findings.append(Finding(
                    "SEAFILE-008", "critical", "Weak Django SECRET_KEY in seahub_settings.py",
                    "seahub_settings.py", idx, "SECRET_KEY too short or default",
                    "Set a 40+ char cryptographically random SECRET_KEY.",
                ))
            if re.search(r"SERVICE_URL\s*=\s*['\"]http://", raw):
                findings.append(Finding(
                    "SEAFILE-009", "medium", "Insecure http:// SERVICE_URL in seahub_settings.py",
                    "seahub_settings.py", idx, raw.strip(),
                    "Use https:// in SERVICE_URL and FILE_SERVER_ROOT.",
                ))
    return findings
