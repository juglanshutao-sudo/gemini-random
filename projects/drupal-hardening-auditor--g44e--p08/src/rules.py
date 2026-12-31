"""Drupal offline hardening rules (CVE-2026-154269 CISA KEV, CVE-2026-132165 CISA KEV)."""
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


def _is_drupal_vulnerable(tag: str) -> bool:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(-(?:rc|beta|alpha)[\w.-]*)?", tag, re.I)
    if not m:
        return False
    ver = (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))
    is_pre = bool(m.group(4))
    if ver[0] < 10:
        return True
    if ver[0] == 10:
        return ver < (10, 6, 24) or (ver == (10, 6, 24) and is_pre)
    if ver[0] == 11:
        if ver[1] < 4:
            return True
        if ver[1] == 4:
            return ver < (11, 4, 15) or (ver == (11, 4, 15) and is_pre)
        if ver[1] == 5:
            return ver < (11, 5, 1) or (ver == (11, 5, 1) and is_pre)
        return False
    if ver[0] == 12:
        return ver < (12, 0, 1) or (ver == (12, 0, 1) and is_pre)
    return False


def _audit_env_map(env: Dict[str, Tuple[str, int]], rel: str) -> List[Finding]:
    out: List[Finding] = []
    if env.get("DRUPAL_INSTALL_PHP_EXPOSED", ("", 0))[0].lower() in ("1", "true", "yes", "on"):
        out.append(Finding(
            "DRUPAL-INST-001", "CRITICAL", "Drupal install.php installer left reachable (SA-CORE-2026-017 / CISA KEV)",
            "DRUPAL_INSTALL_PHP_EXPOSED=true exposes install.php to site takeover (CVE-2026-132165, CVE-2026-136716).",
            rel, env["DRUPAL_INSTALL_PHP_EXPOSED"][1], "Block /core/install.php at the proxy and set DRUPAL_INSTALL_PHP_EXPOSED=false.",
            cve="CVE-2026-132165",
        ))
    if env.get("DRUPAL_JSONAPI_PUBLIC", ("", 0))[0].lower() in ("1", "true", "yes", "on"):
        out.append(Finding(
            "DRUPAL-API-001", "HIGH", "Drupal JSON:API endpoint exposed to anonymous internet traffic",
            "DRUPAL_JSONAPI_PUBLIC=true increases exposure to JSON:API access-control flaws (CVE-2026-154269).",
            rel, env["DRUPAL_JSONAPI_PUBLIC"][1], "Disable JSON:API if unused or restrict /jsonapi access.",
            cve="CVE-2026-154269",
        ))
    for key in ("DRUPAL_HASH_SALT", "MYSQL_PASSWORD", "POSTGRES_PASSWORD"):
        if key in env and is_weak_secret(env[key][0]):
            out.append(Finding(
                "DRUPAL-SEC-001", "HIGH", f"Weak or default secret in {key}",
                f"{key} uses a weak or default secret.",
                rel, env[key][1], f"Rotate {key} to a random >=32-character secret.",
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
            if "drupal" not in img and any(k in img for k in ("mysql", "mariadb", "postgres")):
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "DRUPAL-NET-001", "HIGH", f"Database service '{svc.name}' exposed publicly",
                            f"Port mapping '{port_spec}' binds database service to a non-loopback address.",
                            rel, ln, "Bind database strictly to internal network or 127.0.0.1.",
                        ))
                continue
            if "drupal" in img or "drupal" in svc.name.lower():
                tag, has_digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, has_digest):
                    findings.append(Finding(
                        "DRUPAL-IMG-001", "HIGH", "Mutable or unpinned Drupal container image tag",
                        f"Service '{svc.name}' uses mutable tag '{tag}' without an @sha256 digest.",
                        rel, svc.image_line, "Pin Drupal to 10.6.24+, 11.4.15+, 11.5.1+, or 12.0.1+ with @sha256 digest.",
                        cve="CVE-2026-154269",
                    ))
                if _is_drupal_vulnerable(tag):
                    findings.append(Finding(
                        "DRUPAL-CVE-001", "CRITICAL", "Drupal core vulnerable to JSON:API Information Disclosure (CISA KEV)",
                        f"Service '{svc.name}' runs vulnerable Drupal tag '{tag}' (CVE-2026-154269 / SA-CORE-2026-020).",
                        rel, svc.image_line, "Upgrade to Drupal 10.6.24+, 11.4.15+, 11.5.1+, or 12.0.1+.",
                        cve="CVE-2026-154269",
                    ))
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "DRUPAL-NET-002", "MEDIUM", "Drupal HTTP port exposed publicly",
                            f"Service '{svc.name}' publishes '{port_spec}' on all interfaces.",
                            rel, ln, "Bind Drupal to 127.0.0.1 behind a TLS reverse proxy.",
                        ))
                if svc.privileged:
                    findings.append(Finding(
                        "DRUPAL-PRIV-001", "HIGH", "Privileged container enabled for Drupal",
                        f"Service '{svc.name}' sets privileged: true.",
                        rel, svc.privileged_line, "Remove privileged: true.",
                    ))
    return findings
