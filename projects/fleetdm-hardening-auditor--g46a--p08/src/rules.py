"""FleetDM offline hardening rules (CVE-2026-130762)."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

try:
    from src.engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, is_version_below, is_weak_secret, is_public_bind, rel_path,
    )
except ImportError:
    from engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, is_version_below, is_weak_secret, is_public_bind, rel_path,
    )


def _F(rid: str, sev: str, title: str, msg: str, fp: str, ln: int, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=title, message=msg, file=fp, line=ln, remediation=rem, cve=cve)


def _is_fleet(name: str, image: str) -> bool:
    low = f"{name} {image}".lower()
    return "fleetdm" in low or "fleet/fleet" in low or name.lower() == "fleet"


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for ef in env_files:
        rp = rel_path(ef, target_dir)
        for k, (v, ln) in parse_env_file(ef).items():
            env_map[k.upper()] = (v, ln, rp)

    for cf in compose_files:
        rcf = rel_path(cf, target_dir)
        for svc in parse_compose_services(cf):
            for k, (v, ln) in svc.env.items():
                env_map[k.upper()] = (v, ln, rcf)
            if svc.privileged:
                findings.append(_F("DOCKER-PRIVILEGED", "CRITICAL", "Privileged container mode enabled",
                                   f"Service '{svc.name}' runs with privileged: true", rcf, svc.privileged_line or svc.image_line,
                                   "Remove privileged: true."))
            for port_spec, pln in svc.ports:
                if is_public_bind(port_spec) and any(p in port_spec for p in (":3306", ":6379")):
                    findings.append(_F("FLEET-BACKEND-PUBLIC", "HIGH", "FleetDM MySQL/Redis backend port exposed publicly",
                                       f"Service '{svc.name}' exposes backend port '{port_spec}' publicly", rcf, pln,
                                       "Bind MySQL (3306) and Redis (6379) to internal Docker networks only."))
            if svc.image and _is_fleet(svc.name, svc.image):
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(_F("FLEET-IMG-UNPINNED", "MEDIUM", "Mutable FleetDM image tag",
                                       f"Service '{svc.name}' uses mutable image '{svc.image}'", rcf, svc.image_line,
                                       "Pin FleetDM to >= v4.92.0 or @sha256 digest."))
                if tag and is_version_below(tag, (4, 92, 0)):
                    findings.append(_F("FLEET-CVE-2026-130762", "HIGH", "FleetDM SQL vulnerability (< 4.92.0, CVE-2026-130762)",
                                       f"FleetDM '{svc.image}' (< 4.92.0) is affected by CVE-2026-130762",
                                       rcf, svc.image_line, "Upgrade FleetDM to >= v4.92.0.", cve="CVE-2026-130762"))

    if "FLEET_AUTH_JWT_KEY" in env_map and is_weak_secret(env_map["FLEET_AUTH_JWT_KEY"][0]):
        _, ln, fp = env_map["FLEET_AUTH_JWT_KEY"]
        findings.append(_F("FLEET-WEAK-JWT-KEY", "CRITICAL", "Weak FLEET_AUTH_JWT_KEY configured",
                           "FLEET_AUTH_JWT_KEY is weak or placeholder", fp, ln, "Generate a >= 32-byte random JWT signing key."))
    if "FLEET_SERVER_TLS" in env_map and env_map["FLEET_SERVER_TLS"][0].lower() in ("false", "0", "no"):
        _, ln, fp = env_map["FLEET_SERVER_TLS"]
        findings.append(_F("FLEET-TLS-DISABLED", "HIGH", "FleetDM server TLS disabled",
                           "FLEET_SERVER_TLS=false disables native TLS", fp, ln, "Enable FLEET_SERVER_TLS=true or terminate TLS at an ingress proxy."))
    return findings
