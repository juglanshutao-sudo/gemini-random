"""FleetDM offline security hardening rules (CVE-2026-130762)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from src.engine import (
    Finding,
    collect_config_files,
    is_mutable_tag,
    is_public_bind,
    is_version_below,
    is_weak_secret,
    parse_compose_services,
    parse_env_file,
    parse_image_ref,
    parse_port_target,
    rel_path,
)

def _F(rid: str, sev: str, fp: str, ln: int, msg: str, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=rid, message=msg, file=fp, line=ln, remediation=rem, cve=cve)

MIN_SAFE_VERSION = (4, 92, 0)  # CVE-2026-130762 fixed in >= 4.92.0


def _is_fleet(name: str, image: str) -> bool:
    low = f"{name} {image}".lower()
    return any(tok in low for tok in ("fleetdm", "fleet/fleet", "fleet-server")) or name.lower() == "fleet"


def _merged_env(base_env: Dict[str, Tuple[str, str, int]], svc_env: Dict[str, Tuple[str, int]], svc_file: str) -> Dict[str, Tuple[str, str, int]]:
    out = dict(base_env)
    for k, (v, ln) in svc_env.items():
        out[k.upper()] = (v, svc_file, ln)
    return out


def audit_directory(root: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(root)
    base_env: Dict[str, Tuple[str, str, int]] = {}
    for ef in env_files:
        for k, (v, ln) in parse_env_file(ef).items():
            base_env[k.upper()] = (v, rel_path(ef, root), ln)

    seen_target = False
    for cf in compose_files:
        rf = rel_path(cf, root)
        for svc in parse_compose_services(cf):
            if _is_fleet(svc.name, svc.image):
                seen_target = True
                tag, digest = parse_image_ref(svc.image)
                if is_version_below(tag, MIN_SAFE_VERSION):
                    findings.append(_F(
                        "FLEET-CVE-2026-130762", "CRITICAL", rf, svc.image_line,
                        f"FleetDM image '{svc.image}' is below 4.92.0 (affected by CVE-2026-130762).",
                        "Upgrade FleetDM to >= 4.92.0.",
                        cve="CVE-2026-130762",
                    ))
                if is_mutable_tag(tag, digest):
                    findings.append(_F(
                        "FLEET-MUTABLE-TAG", "MEDIUM", rf, svc.image_line,
                        f"FleetDM image '{svc.image}' uses a mutable tag.",
                        "Pin FleetDM to >= v4.92.0 and/or @sha256 digest.",
                    ))
                svc_env = _merged_env(base_env, svc.env, rf)
                _check_env(svc_env, findings)
            for port_spec, ln in svc.ports:
                if parse_port_target(port_spec) in (3306, 6379) and is_public_bind(port_spec):
                    findings.append(_F(
                        "FLEET-BACKEND-PUBLIC", "HIGH", rf, ln,
                        f"FleetDM MySQL/Redis backend port is publicly exposed ({port_spec}).",
                        "Keep MySQL (3306) and Redis (6379) on private Docker networks or 127.0.0.1.",
                    ))

    if not seen_target and base_env:
        _check_env(base_env, findings)
    return findings


def _check_env(env_map: Dict[str, Tuple[str, str, int]], findings: List[Finding]) -> None:
    if "FLEET_AUTH_JWT_KEY" in env_map:
        val, rf, ln = env_map["FLEET_AUTH_JWT_KEY"]
        if is_weak_secret(val):
            findings.append(_F(
                "FLEET-WEAK-JWT-KEY", "CRITICAL", rf, ln,
                "Weak or default FLEET_AUTH_JWT_KEY enables session token forgery.",
                "Generate a 32-byte random base64 secret for FLEET_AUTH_JWT_KEY.",
            ))
    if "FLEET_SERVER_TLS" in env_map:
        val, rf, ln = env_map["FLEET_SERVER_TLS"]
        if val.strip().lower() in ("false", "0", "no", "off"):
            findings.append(_F(
                "FLEET-TLS-DISABLED", "HIGH", rf, ln,
                "FLEET_SERVER_TLS is disabled; osquery agent telemetry may traverse plaintext HTTP.",
                "Enable FLEET_SERVER_TLS=true or terminate TLS on a trusted ingress proxy.",
            ))
