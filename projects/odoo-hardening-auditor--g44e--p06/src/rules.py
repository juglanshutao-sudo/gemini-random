"""Odoo offline hardening rules (CVE-2026-130028, CVE-2026-130029, CVE-2026-25137)."""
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


def _is_odoo_vulnerable(tag: str) -> bool:
    m = re.search(r"(\d+)\.(\d+)", tag)
    if not m:
        return False
    ver = (int(m.group(1)), int(m.group(2)))
    return ver < (17, 0)


def _audit_env_map(env: Dict[str, Tuple[str, int]], rel: str) -> List[Finding]:
    out: List[Finding] = []
    if env.get("ODOO_LIST_DB", ("", 0))[0].lower() in ("1", "true", "yes", "on"):
        out.append(Finding(
            "ODOO-DB-001", "CRITICAL", "Odoo Database Manager (list_db) exposed",
            "ODOO_LIST_DB=true exposes /web/database/manager for unauthenticated DB enumeration/takeover (CVE-2026-25137 pattern).",
            rel, env["ODOO_LIST_DB"][1], "Set list_db = False (ODOO_LIST_DB=false) in production.",
            cve="CVE-2026-25137",
        ))
    if env.get("ODOO_PROXY_MODE", ("", 0))[0].lower() in ("0", "false", "no", "off"):
        out.append(Finding(
            "ODOO-PROXY-001", "LOW", "Odoo proxy_mode disabled behind reverse proxy",
            "ODOO_PROXY_MODE=false prevents accurate client IP logging and rate limiting.",
            rel, env["ODOO_PROXY_MODE"][1], "Enable proxy_mode = True behind a trusted reverse proxy.",
        ))
    for key in ("ODOO_ADMIN_PASSWD", "POSTGRES_PASSWORD", "PASSWORD"):
        if key in env and is_weak_secret(env[key][0]):
            out.append(Finding(
                "ODOO-SEC-001", "HIGH", f"Weak or default secret in {key}",
                f"{key} uses a weak, short, or default secret.",
                rel, env[key][1], f"Rotate {key} to a strong >=24-character secret.",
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
            findings.extend(_audit_env_map(svc.env, rel))
            img = svc.image.lower()
            if "odoo" not in img and "postgres" in img:
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "ODOO-NET-001", "HIGH", f"Database service '{svc.name}' exposed publicly",
                            f"Port mapping '{port_spec}' binds Postgres to a non-loopback address.",
                            rel, ln, "Remove public port mapping or bind to 127.0.0.1.",
                        ))
                continue
            if "odoo" in img or "odoo" in svc.name.lower():
                tag, has_digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, has_digest):
                    findings.append(Finding(
                        "ODOO-IMG-001", "HIGH", "Mutable or unpinned Odoo container image tag",
                        f"Service '{svc.name}' uses mutable tag '{tag}' without an @sha256 digest.",
                        rel, svc.image_line, "Pin Odoo to a patched 17.0-20.0 build with @sha256 digest.",
                        cve="CVE-2026-130028",
                    ))
                if _is_odoo_vulnerable(tag):
                    findings.append(Finding(
                        "ODOO-CVE-001", "CRITICAL", "Odoo <= 16.0 vulnerable to SQL Injection (ODOO-SA-2026-11-23)",
                        f"Service '{svc.name}' runs Odoo tag '{tag}', affected by CVE-2026-130028.",
                        rel, svc.image_line, "Upgrade to a patched Odoo 17.0+ release and restrict /web/login.",
                        cve="CVE-2026-130028",
                    ))
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "ODOO-NET-002", "MEDIUM", "Odoo HTTP port exposed publicly",
                            f"Service '{svc.name}' publishes '{port_spec}' on all interfaces.",
                            rel, ln, "Bind Odoo to 127.0.0.1 behind a TLS reverse proxy.",
                        ))
                if svc.privileged:
                    findings.append(Finding(
                        "ODOO-PRIV-001", "HIGH", "Privileged container enabled for Odoo",
                        f"Service '{svc.name}' sets privileged: true.",
                        rel, svc.privileged_line, "Remove privileged: true.",
                    ))
    return findings
