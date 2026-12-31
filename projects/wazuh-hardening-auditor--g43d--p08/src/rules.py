"""Wazuh offline security config audit rules (CVE-2026-54084 enrollment DoS)."""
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
        if env.get("WAZUH_AUTH_VERIFY_CA", ("yes", 0))[0].lower() in ("0", "false", "no"):
            findings.append(Finding(
                rule_id="WAZUH-TLS-001",
                severity="HIGH",
                title="Wazuh agent enrollment CA verification disabled",
                message="WAZUH_AUTH_VERIFY_CA=no allows unauthenticated enrollment requests to trigger CVE-2026-54084 NULL dereference DoS.",
                file=rel,
                line=env["WAZUH_AUTH_VERIFY_CA"][1],
                remediation="Set WAZUH_AUTH_VERIFY_CA=yes and enforce mutual TLS on port 1515.",
                cve="CVE-2026-54084",
            ))
        if env.get("WAZUH_AUTH_USE_PASSWORD", ("yes", 0))[0].lower() in ("0", "false", "no"):
            findings.append(Finding(
                rule_id="WAZUH-AUTH-001",
                severity="HIGH",
                title="Wazuh agent enrollment password disabled",
                message="WAZUH_AUTH_USE_PASSWORD=no permits unauthenticated agent registration.",
                file=rel,
                line=env["WAZUH_AUTH_USE_PASSWORD"][1],
                remediation="Enable WAZUH_AUTH_USE_PASSWORD=yes with a strong authd.pass secret.",
                cve="CVE-2026-54084",
            ))
        for key in ("INDEXER_PASSWORD", "API_PASSWORD", "DASHBOARD_PASSWORD"):
            if key in env and is_weak_secret(env[key][0]):
                findings.append(Finding(
                    rule_id="WAZUH-SEC-001",
                    severity="HIGH",
                    title=f"Weak or default credential in {key}",
                    message=f"{key} uses a weak or default Wazuh password.",
                    file=rel,
                    line=env[key][1],
                    remediation=f"Rotate {key} to a random >=24-character password.",
                ))

    for cf in compose_files:
        services = parse_compose_services(cf)
        rel = str(cf.relative_to(target_dir))
        for svc in services:
            img = svc.image.lower()
            is_indexer = "indexer" in img or "opensearch" in img
            if is_indexer:
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            rule_id="WAZUH-NET-001",
                            severity="HIGH",
                            title=f"Wazuh Indexer service '{svc.name}' exposed publicly",
                            message=f"Port mapping '{port_spec}' exposes OpenSearch/Indexer API on 0.0.0.0.",
                            file=rel,
                            line=ln,
                            remediation="Bind Indexer to 127.0.0.1 or internal Docker network only.",
                        ))
                continue
            if "wazuh-manager" in img or "wazuh.manager" in svc.name.lower() or "wazuh-manager" in svc.name.lower():
                tag = parse_image_tag(svc.image)
                if tag in ("latest", ""):
                    findings.append(Finding(
                        rule_id="WAZUH-IMG-001",
                        severity="MEDIUM",
                        title="Unpinned Wazuh Manager image tag",
                        message=f"Image '{svc.image}' uses mutable tag '{tag or 'none'}'.",
                        file=rel,
                        line=svc.image_line,
                        remediation="Pin wazuh/wazuh-manager to >= 4.14.7.",
                        cve="CVE-2026-54084",
                    ))
                elif is_version_below(tag, (4, 14, 7)):
                    findings.append(Finding(
                        rule_id="WAZUH-CVE-2026-54084",
                        severity="HIGH",
                        title="Vulnerable Wazuh Manager version (CVE-2026-54084 Enrollment DoS)",
                        message=f"Wazuh Manager '{svc.image}' (tag {tag}) is affected by w_enrollment_process_agent_key NULL dereference (< 4.14.7).",
                        file=rel,
                        line=svc.image_line,
                        remediation="Upgrade Wazuh Manager to >= 4.14.7.",
                        cve="CVE-2026-54084",
                    ))
                for port_spec, ln in svc.ports:
                    if "1515" in port_spec and is_public_bind(port_spec):
                        findings.append(Finding(
                            rule_id="WAZUH-NET-002",
                            severity="MEDIUM",
                            title="Wazuh enrollment port 1515 exposed on all interfaces",
                            message=f"Port '{port_spec}' exposes authd enrollment port 1515 publicly.",
                            file=rel,
                            line=ln,
                            remediation="Restrict port 1515 to management VLAN/VPN or loopback.",
                            cve="CVE-2026-54084",
                        ))
    return findings
