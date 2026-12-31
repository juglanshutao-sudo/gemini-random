"""Mautic V2 offline security config audit rules (CVE-2026-4776, CVE-2026-115196)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

try:
    from src.engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, is_weak_secret, is_public_bind,
    )
except ImportError:
    from engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, is_weak_secret, is_public_bind,
    )


def _is_vulnerable_mautic_version(tag: str) -> bool:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", tag)
    if not m:
        return False
    ver = tuple(int(x) for x in m.groups())
    if ver[0] == 7:
        return ver < (7, 1, 2)
    if ver[0] == 6:
        return ver < (6, 0, 9)
    if ver[0] == 5:
        return ver < (5, 2, 11)
    if ver[0] <= 4:
        return ver < (4, 4, 20)
    return False


def _audit_env_map(env: Dict[str, Tuple[str, int]], rel: str) -> List[Finding]:
    out: List[Finding] = []
    if env.get("MAUTIC_API_ENABLE_BASIC_AUTH", ("", 0))[0].lower() in ("1", "true", "yes"):
        out.append(Finding(
            "MAUTIC-API-001", "HIGH", "HTTP Basic Auth enabled on Mautic API",
            "MAUTIC_API_ENABLE_BASIC_AUTH=true weakens API auth and broadens CVE-2026-4776 authenticated SQLi attack surface.",
            rel, env["MAUTIC_API_ENABLE_BASIC_AUTH"][1],
            "Disable basic auth (MAUTIC_API_ENABLE_BASIC_AUTH=false) and enforce scoped OAuth2 credentials.",
            cve="CVE-2026-4776",
        ))
    if env.get("MAUTIC_DEBUG", ("", 0))[0].lower() in ("1", "true", "yes"):
        out.append(Finding(
            "MAUTIC-DBG-001", "MEDIUM", "Mautic debug mode enabled",
            "MAUTIC_DEBUG=true exposes Symfony stack traces and SQL errors.",
            rel, env["MAUTIC_DEBUG"][1], "Set MAUTIC_DEBUG=false in production.",
        ))
    for key in ("MAUTIC_DB_PASSWORD", "MAUTIC_SECRET_KEY"):
        if key in env and is_weak_secret(env[key][0]):
            out.append(Finding(
                "MAUTIC-SEC-001", "HIGH", f"Weak or default secret in {key}",
                f"{key} uses a weak, default, or low-entropy value.",
                rel, env[key][1], f"Rotate {key} to a random >=24-character secret.",
            ))
    return out


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    for ef in env_files:
        findings.extend(_audit_env_map(parse_env_file(ef), ef.relative_to(target_dir).as_posix()))

    for cf in compose_files:
        rel = cf.relative_to(target_dir).as_posix()
        for svc in parse_compose_services(cf):
            img = svc.image.lower()
            if any(k in img for k in ("mysql", "mariadb", "postgres", "redis")):
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "MAUTIC-NET-001", "HIGH", f"Database/cache service '{svc.name}' exposed publicly",
                            f"Port mapping '{port_spec}' binds database service to a non-loopback address.",
                            rel, ln, "Remove public port mapping or bind strictly to 127.0.0.1.",
                        ))
                continue
            if "mautic" in img or "mautic" in svc.name.lower():
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(Finding(
                        "MAUTIC-IMG-001", "MEDIUM", "Unpinned or mutable Mautic container image tag",
                        f"Image '{svc.image}' uses mutable tag '{tag or 'none'}'.",
                        rel, svc.image_line, "Pin Mautic image to a patched release (>=7.1.2, >=6.0.9, >=5.2.11) or immutable digest.",
                        cve="CVE-2026-4776",
                    ))
                elif tag and _is_vulnerable_mautic_version(tag):
                    findings.append(Finding(
                        "MAUTIC-CVE-2026-4776", "CRITICAL", "Vulnerable Mautic version (CVE-2026-4776 API SQLi / CVE-2026-115196)",
                        f"Mautic image '{svc.image}' (tag {tag}) is below patched releases 7.1.2 / 6.0.9 / 5.2.11 / 4.4.20.",
                        rel, svc.image_line, "Upgrade Mautic to 7.1.2+, 6.0.9+, 5.2.11+, or 4.4.20+.",
                        cve="CVE-2026-4776",
                    ))
                findings.extend(_audit_env_map(svc.env, rel))
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "MAUTIC-NET-002", "MEDIUM", "Mautic HTTP port bound publicly without loopback proxy",
                            f"Port '{port_spec}' exposes Mautic directly on all interfaces.",
                            rel, ln, "Bind Mautic to 127.0.0.1 and terminate TLS at a reverse proxy.",
                        ))
    return findings
