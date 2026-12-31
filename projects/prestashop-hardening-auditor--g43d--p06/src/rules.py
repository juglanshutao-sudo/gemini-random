"""PrestaShop offline security config audit rules (CVE-2026-129957, CVE-2026-54159)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import List

try:
    from src.engine import (
        Finding,
        collect_config_files,
        parse_env_file,
        parse_compose_services,
        parse_image_tag,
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
        is_weak_secret,
        is_public_bind,
    )


def _is_vulnerable_prestashop(tag: str) -> bool:
    """CVE-2026-129957 fixed in 8.2.9 and 9.2.1."""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", tag)
    if not m:
        return False
    ver = tuple(int(x) for x in m.groups())
    if ver[0] == 9:
        return ver < (9, 2, 1)
    return ver < (8, 2, 9)


def _is_vulnerable_facetedsearch(ver_str: str) -> bool:
    """CVE-2026-54159: ps_facetedsearch >=3.0.0 and <4.0.4."""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", ver_str)
    if not m:
        return False
    ver = tuple(int(x) for x in m.groups())
    return (3, 0, 0) <= ver < (4, 0, 4)


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)

    for ef in env_files:
        env = parse_env_file(ef)
        rel = str(ef.relative_to(target_dir))
        if env.get("PS_DEV_MODE", ("", 0))[0].lower() in ("1", "true", "yes"):
            findings.append(Finding(
                rule_id="PS-DBG-001",
                severity="HIGH",
                title="PrestaShop PS_DEV_MODE enabled in production",
                message="PS_DEV_MODE=1 exposes Symfony profiler, stack traces, and internal paths.",
                file=rel,
                line=env["PS_DEV_MODE"][1],
                remediation="Set PS_DEV_MODE=0 in production.",
            ))
        if env.get("PS_ENABLE_SSL", ("1", 0))[0].lower() in ("0", "false", "no"):
            findings.append(Finding(
                rule_id="PS-TLS-001",
                severity="HIGH",
                title="PrestaShop SSL enforcement disabled",
                message="PS_ENABLE_SSL=0 permits plaintext checkout and back-office session cookies.",
                file=rel,
                line=env["PS_ENABLE_SSL"][1],
                remediation="Set PS_ENABLE_SSL=1 and serve strictly over HTTPS.",
            ))
        if "PS_FACETEDSEARCH_VERSION" in env and _is_vulnerable_facetedsearch(env["PS_FACETEDSEARCH_VERSION"][0]):
            findings.append(Finding(
                rule_id="PS-CVE-2026-54159",
                severity="CRITICAL",
                title="Vulnerable ps_facetedsearch module (CVE-2026-54159 PHP Object Injection RCE)",
                message=f"PS_FACETEDSEARCH_VERSION={env['PS_FACETEDSEARCH_VERSION'][0]} is vulnerable (< 4.0.4).",
                file=rel,
                line=env["PS_FACETEDSEARCH_VERSION"][1],
                remediation="Upgrade prestashop/ps_facetedsearch to >= 4.0.4.",
                cve="CVE-2026-54159",
            ))
        if "PS_FOLDER_ADMIN" in env and env["PS_FOLDER_ADMIN"][0].strip().lower() in ("admin", "admin-dev", "backoffice"):
            findings.append(Finding(
                rule_id="PS-ADM-001",
                severity="MEDIUM",
                title="Predictable PrestaShop back-office folder name",
                message=f"PS_FOLDER_ADMIN='{env['PS_FOLDER_ADMIN'][0]}' is trivially guessable, aiding CVE-2026-129957 targeting.",
                file=rel,
                line=env["PS_FOLDER_ADMIN"][1],
                remediation="Use a high-entropy random back-office path and restrict by IP/VPN.",
                cve="CVE-2026-129957",
            ))
        for key in ("DB_PASSWD", "ADMIN_PASSWD"):
            if key in env and is_weak_secret(env[key][0]):
                findings.append(Finding(
                    rule_id="PS-SEC-001",
                    severity="HIGH",
                    title=f"Weak credential in {key}",
                    message=f"{key} uses a weak or default password.",
                    file=rel,
                    line=env[key][1],
                    remediation=f"Replace {key} with a strong random secret (>=20 chars).",
                ))

    for cf in compose_files:
        services = parse_compose_services(cf)
        rel = str(cf.relative_to(target_dir))
        for svc in services:
            img = svc.image.lower()
            is_db = any(k in img for k in ("mysql", "mariadb", "redis"))
            if is_db:
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            rule_id="PS-NET-001",
                            severity="HIGH",
                            title=f"Database service '{svc.name}' exposed publicly",
                            message=f"Port mapping '{port_spec}' binds DB to 0.0.0.0.",
                            file=rel,
                            line=ln,
                            remediation="Remove public DB port or bind to 127.0.0.1.",
                        ))
                continue
            if "prestashop" in img or "prestashop" in svc.name.lower():
                tag = parse_image_tag(svc.image)
                if tag in ("latest", ""):
                    findings.append(Finding(
                        rule_id="PS-IMG-001",
                        severity="MEDIUM",
                        title="Unpinned PrestaShop container image",
                        message=f"Image '{svc.image}' does not pin a patched release tag.",
                        file=rel,
                        line=svc.image_line,
                        remediation="Pin image to prestashop/prestashop:8.2.9 or 9.2.1+.",
                        cve="CVE-2026-129957",
                    ))
                elif _is_vulnerable_prestashop(tag):
                    findings.append(Finding(
                        rule_id="PS-CVE-2026-129957",
                        severity="CRITICAL",
                        title="Vulnerable PrestaShop core version (CVE-2026-129957 Path Traversal RCE)",
                        message=f"PrestaShop image '{svc.image}' (tag {tag}) is below fixed releases 8.2.9 / 9.2.1.",
                        file=rel,
                        line=svc.image_line,
                        remediation="Upgrade PrestaShop to >= 8.2.9 (8.x) or >= 9.2.1 (9.x).",
                        cve="CVE-2026-129957",
                    ))
    return findings
