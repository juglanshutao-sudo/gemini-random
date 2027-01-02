"""Seafile Server offline security auditor (V2 Hardened — CVE-2026-30587 / GHSA-rqj3-x344-qvxc)."""
from __future__ import annotations
import re
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, extract_compose_services, extract_service_env,
    compose_files_in, extract_image_tag, resolve_var, parse_semver, is_weak_secret, is_port_public,
)


def _is_vulnerable_seafile_version(image: str) -> bool:
    tag = extract_image_tag(image)
    if tag is None or tag in ("latest", "stable", "12.0-latest", "13.0-latest"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return True
    maj, min_, pat, suf = sv
    is_pro = ("pro" in suf) or ("pro" in image.lower())
    if maj < 12:
        return True
    if maj == 12 and min_ == 0:
        return (pat < 20) if is_pro else (pat <= 14)
    if maj == 13 and min_ == 0:
        return pat < 17
    return False


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_flat = {k: v for k, (v, _) in parse_env_file(target / ".env").items()}

    for cpath in compose_files_in(target):
        cname = cpath.name
        services, lmap = extract_compose_services(cpath)
        for sname, svc in services.items():
            if not isinstance(svc, dict):
                continue
            line = lmap.get(f"{sname}.image", lmap.get(sname, 1))
            img = resolve_var(str(svc.get("image", "")), env_flat)
            s_env = {**env_flat, **extract_service_env(svc, target)}

            if "seafile" in img.lower() or "seadoc" in img.lower():
                vuln_ver = _is_vulnerable_seafile_version(img)
                if vuln_ver:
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
                            cname, lmap.get(f"{sname}.environment", line),
                            f"SEAFILE_SERVER_LETSENCRYPT=false, protocol={proto}",
                            "Enable TLS (SEAFILE_SERVER_LETSENCRYPT=true or HTTPS reverse proxy).",
                        ))
                if "JWT_PRIVATE_KEY_FILE" not in s_env and is_weak_secret(s_env.get("JWT_PRIVATE_KEY", ""), min_len=32):
                    findings.append(Finding(
                        "SEAFILE-003", "critical",
                        "Weak or missing JWT_PRIVATE_KEY for Seafile/Seadoc WebSocket auth",
                        cname, lmap.get(f"{sname}.environment", line),
                        "JWT_PRIVATE_KEY missing or < 32 chars",
                        "Generate a 32+ byte random JWT_PRIVATE_KEY.",
                    ))
                if "SEAFILE_ADMIN_PASSWORD_FILE" not in s_env and is_weak_secret(s_env.get("SEAFILE_ADMIN_PASSWORD", ""), min_len=12):
                    findings.append(Finding(
                        "SEAFILE-004", "high",
                        "Weak or default SEAFILE_ADMIN_PASSWORD",
                        cname, lmap.get(f"{sname}.environment", line),
                        "SEAFILE_ADMIN_PASSWORD weak/default",
                        "Set a strong random admin password (>= 12 chars).",
                    ))
                if s_env.get("ENABLE_SEADOC", "").lower() in ("true", "1") and vuln_ver:
                    findings.append(Finding(
                        "SEAFILE-005", "high",
                        "Seadoc collaborative editor enabled on vulnerable Seafile build",
                        cname, lmap.get(f"{sname}.environment", line),
                        f"ENABLE_SEADOC=true with image={img}",
                        "Upgrade Seafile/Seadoc to >= 13.0.17 or disable ENABLE_SEADOC until patched.",
                        "CVE-2026-30587",
                    ))
                for p in (svc.get("ports") or []):
                    if is_port_public(p, s_env) and any(x in str(p) for x in ("8082", "8000", "7070")):
                        findings.append(Finding(
                            "SEAFILE-006", "medium",
                            "Internal Seafile/Seadoc backend port exposed on 0.0.0.0",
                            cname, lmap.get(f"{sname}.ports", line), f"port={p}",
                            "Bind internal Seafile/Seadoc ports to 127.0.0.1 behind a TLS reverse proxy.",
                        ))

    sh = target / "seahub_settings.py"
    if sh.is_file():
        for idx, raw in enumerate(sh.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if re.match(r"^DEBUG\s*=\s*True\b", stripped):
                findings.append(Finding(
                    "SEAFILE-007", "high", "Seahub DEBUG=True in production",
                    "seahub_settings.py", idx, stripped,
                    "Set DEBUG = False in seahub_settings.py.",
                ))
            m = re.match(r"^SECRET_KEY\s*=\s*['\"]([^'\"]*)['\"]", stripped)
            if m and is_weak_secret(m.group(1), min_len=32):
                findings.append(Finding(
                    "SEAFILE-008", "critical", "Weak Django SECRET_KEY in seahub_settings.py",
                    "seahub_settings.py", idx, "SECRET_KEY too short or default",
                    "Set a 40+ char cryptographically random SECRET_KEY.",
                ))
            if re.match(r"^(SERVICE_URL|FILE_SERVER_ROOT)\s*=\s*['\"]http://", stripped, re.I):
                findings.append(Finding(
                    "SEAFILE-009", "medium", "Insecure http:// URL in seahub_settings.py",
                    "seahub_settings.py", idx, stripped,
                    "Use https:// in SERVICE_URL and FILE_SERVER_ROOT.",
                ))
    return findings
