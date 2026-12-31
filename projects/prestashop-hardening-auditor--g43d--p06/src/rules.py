"""PrestaShop V2 offline security config audit rules (CVE-2026-129957, CVE-2026-54159)."""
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


def _is_vulnerable_prestashop(tag: str) -> bool:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", tag)
    if not m:
        return False
    ver = tuple(int(x) for x in m.groups())
    return ver < (9, 2, 1) if ver[0] == 9 else ver < (8, 2, 9)


def _is_vulnerable_facetedsearch(ver_str: str) -> bool:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", ver_str)
    if not m:
        return False
    ver = (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))
    return (3, 0, 0) <= ver < (4, 0, 4)


def _audit_env_map(env: Dict[str, Tuple[str, int]], rel: str) -> List[Finding]:
    out: List[Finding] = []
    if env.get("PS_DEV_MODE", ("", 0))[0].lower() in ("1", "true", "yes"):
        out.append(Finding("PS-DBG-001", "HIGH", "PrestaShop PS_DEV_MODE enabled in production",
                           "PS_DEV_MODE=1 exposes Symfony profiler and stack traces.", rel, env["PS_DEV_MODE"][1], "Set PS_DEV_MODE=0."))
    if env.get("PS_ENABLE_SSL", ("1", 0))[0].lower() in ("0", "false", "no"):
        out.append(Finding("PS-TLS-001", "HIGH", "PrestaShop SSL enforcement disabled",
                           "PS_ENABLE_SSL=0 permits plaintext checkout and back-office session cookies.", rel, env["PS_ENABLE_SSL"][1], "Set PS_ENABLE_SSL=1."))
    if "PS_FACETEDSEARCH_VERSION" in env and _is_vulnerable_facetedsearch(env["PS_FACETEDSEARCH_VERSION"][0]):
        out.append(Finding("PS-CVE-2026-54159", "CRITICAL", "Vulnerable ps_facetedsearch module (CVE-2026-54159 PHP Object Injection RCE)",
                           f"PS_FACETEDSEARCH_VERSION={env['PS_FACETEDSEARCH_VERSION'][0]} is vulnerable (< 4.0.4).",
                           rel, env["PS_FACETEDSEARCH_VERSION"][1], "Upgrade prestashop/ps_facetedsearch to >= 4.0.4.", cve="CVE-2026-54159"))
    if "PS_FOLDER_ADMIN" in env and env["PS_FOLDER_ADMIN"][0].strip().lower() in ("admin", "admin-dev", "backoffice"):
        out.append(Finding("PS-ADM-001", "MEDIUM", "Predictable PrestaShop back-office folder name",
                           f"PS_FOLDER_ADMIN='{env['PS_FOLDER_ADMIN'][0]}' is trivially guessable.",
                           rel, env["PS_FOLDER_ADMIN"][1], "Use a high-entropy random back-office path.", cve="CVE-2026-129957"))
    for key in ("DB_PASSWD", "ADMIN_PASSWD"):
        if key in env and is_weak_secret(env[key][0]):
            out.append(Finding("PS-SEC-001", "HIGH", f"Weak credential in {key}", f"{key} uses a weak or default password.",
                               rel, env[key][1], f"Replace {key} with a strong random secret (>=20 chars)."))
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
                        findings.append(Finding("PS-NET-001", "HIGH", f"Database service '{svc.name}' exposed publicly",
                                                f"Port mapping '{port_spec}' binds DB publicly.", rel, ln, "Bind DB to 127.0.0.1 or internal network."))
                continue
            if "prestashop" in img or "prestashop" in svc.name.lower():
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(Finding("PS-IMG-001", "MEDIUM", "Unpinned or mutable PrestaShop container image",
                                            f"Image '{svc.image}' uses mutable tag '{tag or 'none'}'.", rel, svc.image_line,
                                            "Pin image to prestashop/prestashop:8.2.9 or 9.2.1+.", cve="CVE-2026-129957"))
                elif tag and _is_vulnerable_prestashop(tag):
                    findings.append(Finding("PS-CVE-2026-129957", "CRITICAL", "Vulnerable PrestaShop core version (CVE-2026-129957 Path Traversal RCE)",
                                            f"PrestaShop image '{svc.image}' (tag {tag}) is below 8.2.9 / 9.2.1.", rel, svc.image_line,
                                            "Upgrade PrestaShop to >= 8.2.9 (8.x) or >= 9.2.1 (9.x).", cve="CVE-2026-129957"))
                findings.extend(_audit_env_map(svc.env, rel))
    return findings
