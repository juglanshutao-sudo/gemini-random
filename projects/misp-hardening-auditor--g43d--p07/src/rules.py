"""MISP V2 offline security config audit rules (CVE-2026-39962 LDAP Injection)."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

try:
    from src.engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, is_version_below, is_weak_secret, is_public_bind,
    )
except ImportError:
    from engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, is_version_below, is_weak_secret, is_public_bind,
    )


def _audit_env_map(env: Dict[str, Tuple[str, int]], rel: str) -> List[Finding]:
    out: List[Finding] = []
    if env.get("MISP_APACHE_LDAP_AUTH", ("", 0))[0].lower() in ("1", "true", "yes"):
        out.append(Finding("MISP-LDAP-001", "HIGH", "ApacheAuthenticate LDAP auth enabled (CVE-2026-39962 surface)",
                           "MISP_APACHE_LDAP_AUTH=true activates ApacheAuthenticate.php vulnerable prior to 2.5.36.",
                           rel, env["MISP_APACHE_LDAP_AUTH"][1], "Upgrade MISP to >= 2.5.36 or migrate to OIDC.", cve="CVE-2026-39962"))
    if env.get("MISP_DEBUG", ("", 0))[0].strip() not in ("", "0", "false", "False"):
        out.append(Finding("MISP-DBG-001", "MEDIUM", "MISP CakePHP debug level non-zero",
                           f"MISP_DEBUG={env['MISP_DEBUG'][0]} exposes internal queries.", rel, env["MISP_DEBUG"][1], "Set MISP_DEBUG=0."))
    for key in ("MYSQL_PASSWORD", "MISP_ADMIN_PASSPHRASE", "SECURITY_SALT"):
        if key in env and is_weak_secret(env[key][0]):
            out.append(Finding("MISP-SEC-001", "HIGH", f"Weak or default secret in {key}",
                               f"{key} uses a weak or default value.", rel, env[key][1], f"Rotate {key} to a random >=24-char secret."))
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
                        findings.append(Finding("MISP-NET-001", "HIGH", f"Database/Redis service '{svc.name}' exposed publicly",
                                                f"Port mapping '{port_spec}' binds backend store publicly.", rel, ln, "Keep DB/Redis internal."))
                continue
            if "misp" in img or "misp" in svc.name.lower():
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(Finding("MISP-IMG-001", "MEDIUM", "Unpinned or mutable MISP container image tag",
                                            f"Image '{svc.image}' uses mutable tag '{tag or 'none'}'.", rel, svc.image_line,
                                            "Pin MISP image to >= v2.5.36.", cve="CVE-2026-39962"))
                elif tag and is_version_below(tag, (2, 5, 36)):
                    findings.append(Finding("MISP-CVE-2026-39962", "CRITICAL", "Vulnerable MISP version (CVE-2026-39962 LDAP Injection)",
                                            f"MISP image '{svc.image}' (tag {tag}) is below patched release 2.5.36.", rel, svc.image_line,
                                            "Upgrade MISP to >= 2.5.36.", cve="CVE-2026-39962"))
                findings.extend(_audit_env_map(svc.env, rel))
    return findings
