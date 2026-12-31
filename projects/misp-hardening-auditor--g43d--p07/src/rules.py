"""MISP offline security config audit rules (CVE-2026-39962 LDAP Injection)."""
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


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)

    for ef in env_files:
        env = parse_env_file(ef)
        rel = str(ef.relative_to(target_dir))
        if env.get("MISP_APACHE_LDAP_AUTH", ("", 0))[0].lower() in ("1", "true", "yes"):
            findings.append(Finding(
                rule_id="MISP-LDAP-001",
                severity="HIGH",
                title="ApacheAuthenticate LDAP auth enabled (CVE-2026-39962 surface)",
                message="MISP_APACHE_LDAP_AUTH=true activates ApacheAuthenticate.php which is vulnerable to LDAP injection prior to 2.5.36.",
                file=rel,
                line=env["MISP_APACHE_LDAP_AUTH"][1],
                remediation="Upgrade MISP to >= 2.5.36 and enforce strict LDAP filter escaping or migrate to OIDC.",
                cve="CVE-2026-39962",
            ))
        if env.get("MISP_DEBUG", ("", 0))[0].strip() not in ("", "0", "false", "False"):
            findings.append(Finding(
                rule_id="MISP-DBG-001",
                severity="MEDIUM",
                title="MISP CakePHP debug level non-zero",
                message=f"MISP_DEBUG={env['MISP_DEBUG'][0]} exposes internal queries and traces.",
                file=rel,
                line=env["MISP_DEBUG"][1],
                remediation="Set MISP_DEBUG=0 in production.",
            ))
        for key in ("MYSQL_PASSWORD", "MISP_ADMIN_PASSPHRASE", "SECURITY_SALT"):
            if key in env and is_weak_secret(env[key][0]):
                findings.append(Finding(
                    rule_id="MISP-SEC-001",
                    severity="HIGH",
                    title=f"Weak or default secret in {key}",
                    message=f"{key} uses a weak or default value.",
                    file=rel,
                    line=env[key][1],
                    remediation=f"Set {key} to a cryptographically random string (>=24 chars).",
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
                            rule_id="MISP-NET-001",
                            severity="HIGH",
                            title=f"Database/Redis service '{svc.name}' exposed publicly",
                            message=f"Port mapping '{port_spec}' binds backend store to 0.0.0.0.",
                            file=rel,
                            line=ln,
                            remediation="Keep database and Redis internal to the Docker network.",
                        ))
                continue
            if "misp" in img or "misp" in svc.name.lower():
                tag = parse_image_tag(svc.image)
                if tag in ("latest", ""):
                    findings.append(Finding(
                        rule_id="MISP-IMG-001",
                        severity="MEDIUM",
                        title="Unpinned MISP container image tag",
                        message=f"Image '{svc.image}' uses mutable tag '{tag or 'none'}'.",
                        file=rel,
                        line=svc.image_line,
                        remediation="Pin MISP image to >= v2.5.36.",
                        cve="CVE-2026-39962",
                    ))
                elif is_version_below(tag, (2, 5, 36)):
                    findings.append(Finding(
                        rule_id="MISP-CVE-2026-39962",
                        severity="CRITICAL",
                        title="Vulnerable MISP version (CVE-2026-39962 ApacheAuthenticate LDAP Injection)",
                        message=f"MISP image '{svc.image}' (tag {tag}) is below patched release 2.5.36.",
                        file=rel,
                        line=svc.image_line,
                        remediation="Upgrade MISP to >= 2.5.36.",
                        cve="CVE-2026-39962",
                    ))
    return findings
