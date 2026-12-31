"""Mautic offline security config audit rules (CVE-2026-4776, CVE-2026-115196)."""
from __future__ import annotations

from pathlib import Path
from typing import List

try:
    from src.engine import (
        Finding,
        collect_config_files,
        parse_env_file,
        parse_compose_services,
        parse_image_tag,
        is_version_below,
        is_weak_secret,
        is_public_bind,
    )
except ImportError:
    from engine import (
        Finding,
        collect_config_files,
        parse_env_file,
        parse_compose_services,
        parse_image_tag,
        is_version_below,
        is_weak_secret,
        is_public_bind,
    )


def _is_vulnerable_mautic_version(tag: str) -> bool:
    """CVE-2026-4776 fixed in 7.1.2, 6.0.9, 5.2.11, 4.4.20."""
    import re
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", tag)
    if not m:
        return False
    ver = tuple(int(x) for x in m.groups())
    major = ver[0]
    if major == 7:
        return ver < (7, 1, 2)
    if major == 6:
        return ver < (6, 0, 9)
    if major == 5:
        return ver < (5, 2, 11)
    if major <= 4:
        return ver < (4, 4, 20)
    return False


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)

    for ef in env_files:
        env = parse_env_file(ef)
        rel = str(ef.relative_to(target_dir))
        if env.get("MAUTIC_API_ENABLE_BASIC_AUTH", ("", 0))[0].lower() in ("1", "true", "yes"):
            findings.append(Finding(
                rule_id="MAUTIC-API-001",
                severity="HIGH",
                title="HTTP Basic Auth enabled on Mautic API",
                message="MAUTIC_API_ENABLE_BASIC_AUTH=true weakens API auth and broadens CVE-2026-4776 authenticated SQLi attack surface.",
                file=rel,
                line=env["MAUTIC_API_ENABLE_BASIC_AUTH"][1],
                remediation="Disable basic auth (MAUTIC_API_ENABLE_BASIC_AUTH=false) and enforce scoped OAuth2 credentials.",
                cve="CVE-2026-4776",
            ))
        if env.get("MAUTIC_DEBUG", ("", 0))[0].lower() in ("1", "true", "yes"):
            findings.append(Finding(
                rule_id="MAUTIC-DBG-001",
                severity="MEDIUM",
                title="Mautic debug mode enabled",
                message="MAUTIC_DEBUG=true exposes Symfony stack traces and SQL errors.",
                file=rel,
                line=env["MAUTIC_DEBUG"][1],
                remediation="Set MAUTIC_DEBUG=false in production.",
            ))
        for key in ("MAUTIC_DB_PASSWORD", "MAUTIC_SECRET_KEY"):
            if key in env and is_weak_secret(env[key][0]):
                findings.append(Finding(
                    rule_id="MAUTIC-SEC-001",
                    severity="HIGH",
                    title=f"Weak or default secret in {key}",
                    message=f"{key} uses a weak, default, or short value.",
                    file=rel,
                    line=env[key][1],
                    remediation=f"Rotate {key} to a random >=24-character secret.",
                ))

    for cf in compose_files:
        services = parse_compose_services(cf)
        rel = str(cf.relative_to(target_dir))
        for svc in services:
            img = svc.image.lower()
            is_db = any(k in img for k in ("mysql", "mariadb", "postgres", "redis"))
            if is_db:
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            rule_id="MAUTIC-NET-001",
                            severity="HIGH",
                            title=f"Database/cache service '{svc.name}' exposed publicly",
                            message=f"Port mapping '{port_spec}' binds database service to 0.0.0.0.",
                            file=rel,
                            line=ln,
                            remediation="Remove public port mapping or bind strictly to 127.0.0.1.",
                        ))
                continue
            if "mautic" in img or "mautic" in svc.name.lower():
                tag = parse_image_tag(svc.image)
                if tag in ("latest", ""):
                    findings.append(Finding(
                        rule_id="MAUTIC-IMG-001",
                        severity="MEDIUM",
                        title="Unpinned Mautic container image tag",
                        message=f"Image '{svc.image}' uses mutable tag '{tag or 'none'}'.",
                        file=rel,
                        line=svc.image_line,
                        remediation="Pin Mautic image to a patched release (>=7.1.2, >=6.0.9, or >=5.2.11).",
                        cve="CVE-2026-4776",
                    ))
                elif _is_vulnerable_mautic_version(tag):
                    findings.append(Finding(
                        rule_id="MAUTIC-CVE-2026-4776",
                        severity="CRITICAL",
                        title="Vulnerable Mautic version (CVE-2026-4776 API SQLi / CVE-2026-115196)",
                        message=f"Mautic image '{svc.image}' (tag {tag}) is below patched releases 7.1.2 / 6.0.9 / 5.2.11 / 4.4.20.",
                        file=rel,
                        line=svc.image_line,
                        remediation="Upgrade Mautic to 7.1.2+, 6.0.9+, 5.2.11+, or 4.4.20+.",
                        cve="CVE-2026-4776",
                    ))
                if svc.env.get("MAUTIC_API_ENABLE_BASIC_AUTH", ("", 0))[0].lower() in ("1", "true", "yes"):
                    findings.append(Finding(
                        rule_id="MAUTIC-API-001",
                        severity="HIGH",
                        title="HTTP Basic Auth enabled on Mautic API in compose",
                        message="MAUTIC_API_ENABLE_BASIC_AUTH=true broadens CVE-2026-4776 attack surface.",
                        file=rel,
                        line=svc.env["MAUTIC_API_ENABLE_BASIC_AUTH"][1],
                        remediation="Set MAUTIC_API_ENABLE_BASIC_AUTH=false.",
                        cve="CVE-2026-4776",
                    ))
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            rule_id="MAUTIC-NET-002",
                            severity="MEDIUM",
                            title="Mautic HTTP port bound publicly without loopback proxy",
                            message=f"Port '{port_spec}' exposes Mautic directly on all interfaces.",
                            file=rel,
                            line=ln,
                            remediation="Bind Mautic to 127.0.0.1 and terminate TLS at a reverse proxy.",
                        ))
    return findings
