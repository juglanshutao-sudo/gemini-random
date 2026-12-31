"""Wazuh V2 offline security config audit rules (CVE-2026-54084 enrollment DoS)."""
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
    if env.get("WAZUH_AUTH_VERIFY_CA", ("yes", 0))[0].lower() in ("0", "false", "no"):
        out.append(Finding("WAZUH-TLS-001", "HIGH", "Wazuh agent enrollment CA verification disabled",
                           "WAZUH_AUTH_VERIFY_CA=no allows unauthenticated enrollment requests to trigger CVE-2026-54084 DoS.",
                           rel, env["WAZUH_AUTH_VERIFY_CA"][1], "Set WAZUH_AUTH_VERIFY_CA=yes and enforce mTLS.", cve="CVE-2026-54084"))
    if env.get("WAZUH_AUTH_USE_PASSWORD", ("yes", 0))[0].lower() in ("0", "false", "no"):
        out.append(Finding("WAZUH-AUTH-001", "HIGH", "Wazuh agent enrollment password disabled",
                           "WAZUH_AUTH_USE_PASSWORD=no permits unauthenticated agent registration.",
                           rel, env["WAZUH_AUTH_USE_PASSWORD"][1], "Enable WAZUH_AUTH_USE_PASSWORD=yes.", cve="CVE-2026-54084"))
    for key in ("INDEXER_PASSWORD", "API_PASSWORD", "DASHBOARD_PASSWORD"):
        if key in env and is_weak_secret(env[key][0]):
            out.append(Finding("WAZUH-SEC-001", "HIGH", f"Weak or default credential in {key}",
                               f"{key} uses a weak or default password.", rel, env[key][1], f"Rotate {key} to a random >=24-char secret."))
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
            if "indexer" in img or "opensearch" in img:
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding("WAZUH-NET-001", "HIGH", f"Wazuh Indexer '{svc.name}' exposed publicly",
                                                f"Port '{port_spec}' exposes OpenSearch/Indexer publicly.", rel, ln, "Bind Indexer to 127.0.0.1."))
                continue
            if "wazuh-manager" in img or "wazuh.manager" in svc.name.lower() or "wazuh-manager" in svc.name.lower():
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(Finding("WAZUH-IMG-001", "MEDIUM", "Unpinned or mutable Wazuh Manager image tag",
                                            f"Image '{svc.image}' uses mutable tag '{tag or 'none'}'.", rel, svc.image_line,
                                            "Pin wazuh/wazuh-manager to >= 4.14.7.", cve="CVE-2026-54084"))
                elif tag and is_version_below(tag, (4, 14, 7)):
                    findings.append(Finding("WAZUH-CVE-2026-54084", "HIGH", "Vulnerable Wazuh Manager version (CVE-2026-54084 Enrollment DoS)",
                                            f"Wazuh Manager '{svc.image}' (tag {tag}) is below patched release 4.14.7.", rel, svc.image_line,
                                            "Upgrade Wazuh Manager to >= 4.14.7.", cve="CVE-2026-54084"))
                findings.extend(_audit_env_map(svc.env, rel))
                for port_spec, ln in svc.ports:
                    if "1515" in port_spec and is_public_bind(port_spec):
                        findings.append(Finding("WAZUH-NET-002", "MEDIUM", "Wazuh enrollment port 1515 exposed publicly",
                                                f"Port '{port_spec}' exposes authd port 1515 publicly.", rel, ln,
                                                "Restrict port 1515 to management VLAN/VPN or loopback.", cve="CVE-2026-54084"))
    return findings
