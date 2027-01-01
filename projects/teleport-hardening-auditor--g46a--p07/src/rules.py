"""Teleport offline security hardening rules (CVE-2026-150024 & CVE-2026-150025)."""

from __future__ import annotations

import posixpath
from pathlib import Path
from typing import Dict, List, Tuple

from src.engine import (
    Finding,
    collect_config_files,
    is_mutable_tag,
    is_public_bind,
    is_version_below,
    parse_compose_services,
    parse_env_file,
    parse_image_ref,
    parse_port_target,
    parse_semver,
    rel_path,
)

def _F(rid: str, sev: str, fp: str, ln: int, msg: str, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=rid, message=msg, file=fp, line=ln, remediation=rem, cve=cve)

MIN_SAFE_VERSION = (19, 0, 3)  # CVE-2026-150024 affects 17.5.0 .. 19.0.2; fixed in >= 19.0.3


def _is_teleport(name: str, image: str) -> bool:
    low = f"{name} {image}".lower()
    return "teleport" in low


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
            if _is_teleport(svc.name, svc.image):
                seen_target = True
                tag, digest = parse_image_ref(svc.image)
                pv = parse_semver(tag)
                if pv:
                    ver, is_pre = pv
                    if (17, 5, 0) <= ver < MIN_SAFE_VERSION or (ver == MIN_SAFE_VERSION and is_pre):
                        findings.append(_F(
                            "TELEPORT-CVE-2026-150024", "HIGH", rf, svc.image_line,
                            f"Teleport '{svc.image}' falls in 17.5.0–19.0.2 (CVE-2026-150024 hardware key agent hijacking).",
                            "Upgrade Teleport to >= 19.0.3.",
                            cve="CVE-2026-150024",
                        ))
                    if is_version_below(tag, MIN_SAFE_VERSION):
                        findings.append(_F(
                            "TELEPORT-CVE-2026-150025", "HIGH", rf, svc.image_line,
                            f"Teleport '{svc.image}' is below 19.0.3 (CVE-2026-150025 proxy desktop access DoS).",
                            "Upgrade Teleport Proxy & Auth services to >= 19.0.3.",
                            cve="CVE-2026-150025",
                        ))
                if is_mutable_tag(tag, digest):
                    findings.append(_F(
                        "TELEPORT-MUTABLE-TAG", "MEDIUM", rf, svc.image_line,
                        f"Teleport image '{svc.image}' uses a mutable tag.",
                        "Pin Teleport to >= 19.0.3 and/or @sha256 digest.",
                    ))
                svc_env = _merged_env(base_env, svc.env, rf)
                _check_env(svc_env, findings)
            for port_spec, ln in svc.ports:
                if parse_port_target(port_spec) == 3025 and is_public_bind(port_spec):
                    findings.append(_F(
                        "TELEPORT-AUTH-PORT-PUBLIC", "CRITICAL", rf, ln,
                        f"Teleport Auth Server port 3025 is exposed on a public interface ({port_spec}).",
                        "Restrict Auth port 3025 to internal/loopback networks; expose only Proxy ports externally.",
                    ))

    if not seen_target and base_env:
        _check_env(base_env, findings)
    return findings


def _check_env(env_map: Dict[str, Tuple[str, str, int]], findings: List[Finding]) -> None:
    if "TMPDIR" in env_map:
        val, rf, ln = env_map["TMPDIR"]
        norm = posixpath.normpath(val.strip())
        if norm in ("/tmp", "/var/tmp") or norm.startswith(("/tmp/", "/var/tmp/")):
            findings.append(_F(
                "TELEPORT-SHARED-TMPDIR", "HIGH", rf, ln,
                f"TMPDIR is set to shared world-writable path '{val}', increasing PIV socket hijacking risk (CVE-2026-150024).",
                "Use a per-user 0700 private runtime directory for TMPDIR.",
                cve="CVE-2026-150024",
            ))
