"""Teleport offline hardening rules (CVE-2026-150024, CVE-2026-150025)."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

try:
    from src.engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, parse_semver, is_public_bind, rel_path,
    )
except ImportError:
    from engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, parse_semver, is_public_bind, rel_path,
    )


def _F(rid: str, sev: str, title: str, msg: str, fp: str, ln: int, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=title, message=msg, file=fp, line=ln, remediation=rem, cve=cve)


def _is_teleport(name: str, image: str) -> bool:
    return "teleport" in f"{name} {image}".lower()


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
                if is_public_bind(port_spec) and ":3025" in port_spec:
                    findings.append(_F("TELEPORT-AUTH-PORT-PUBLIC", "HIGH", "Teleport Auth Server port 3025 exposed publicly",
                                       f"Service '{svc.name}' exposes Teleport Auth port '{port_spec}' publicly", rcf, pln,
                                       "Bind Auth port 3025 to internal networks only; expose only Proxy (3080/443)."))
            if svc.image and _is_teleport(svc.name, svc.image):
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(_F("TELEPORT-IMG-UNPINNED", "MEDIUM", "Mutable Teleport image tag",
                                       f"Service '{svc.name}' uses mutable image '{svc.image}'", rcf, svc.image_line,
                                       "Pin Teleport to a patched release tag or @sha256 digest."))
                pv = parse_semver(tag) if tag else None
                if pv:
                    ver, is_pre = pv
                    if (17, 5, 0) <= ver <= (19, 0, 2) or (ver == (19, 0, 3) and is_pre):
                        findings.append(_F("TELEPORT-CVE-2026-150024", "HIGH", "Teleport Hardware Key Agent hijacking via shared TMPDIR (CVE-2026-150024)",
                                           f"Teleport '{svc.image}' (17.5.0-19.0.2) is affected by CVE-2026-150024 hardware key agent hijacking",
                                           rcf, svc.image_line, "Upgrade Teleport past 19.0.2 and set a private user-owned TMPDIR.",
                                           cve="CVE-2026-150024"))
                        findings.append(_F("TELEPORT-CVE-2026-150025", "HIGH", "Teleport Proxy Desktop Access memory exhaustion DoS (CVE-2026-150025)",
                                           f"Teleport '{svc.image}' may be affected by CVE-2026-150025 Windows Desktop Access DoS",
                                           rcf, svc.image_line, "Upgrade Teleport past 19.0.2 or disable unused Windows Desktop Access.",
                                           cve="CVE-2026-150025"))

    if "TMPDIR" in env_map and env_map["TMPDIR"][0].strip() in ("/tmp", "/var/tmp"):
        _, ln, fp = env_map["TMPDIR"]
        findings.append(_F("TELEPORT-SHARED-TMPDIR", "MEDIUM", "Teleport uses shared world-writable TMPDIR",
                           "Shared /tmp TMPDIR increases exposure to CVE-2026-150024 .Teleport-PIV hijacking",
                           fp, ln, "Set TMPDIR to a private 0700 directory owned by the Teleport user.", cve="CVE-2026-150024"))
    return findings
