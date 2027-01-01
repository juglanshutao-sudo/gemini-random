"""ZITADEL offline hardening rules (CVE-2026-155597, CVE-2026-155592)."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

try:
    from src.engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, parse_semver, is_weak_secret, is_public_bind, rel_path,
    )
except ImportError:
    from engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, parse_semver, is_weak_secret, is_public_bind, rel_path,
    )


def _F(rid: str, sev: str, title: str, msg: str, fp: str, ln: int, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=title, message=msg, file=fp, line=ln, remediation=rem, cve=cve)


def _is_zitadel(svc_name: str, image: str) -> bool:
    return "zitadel" in image.lower() or "zitadel" in svc_name.lower()


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for ef in env_files:
        rp = rel_path(ef, target_dir)
        for k, (v, ln) in parse_env_file(ef).items():
            env_map[k] = (v, ln, rp)

    for cf in compose_files:
        rcf = rel_path(cf, target_dir)
        for svc in parse_compose_services(cf):
            for k, (v, ln) in svc.env.items():
                env_map[k] = (v, ln, rcf)
            if svc.privileged:
                findings.append(_F("DOCKER-PRIVILEGED", "CRITICAL", "Privileged container mode enabled",
                                   f"Service '{svc.name}' runs with privileged: true", rcf, svc.privileged_line or svc.image_line,
                                   "Remove privileged: true."))
            for port_spec, pln in svc.ports:
                if is_public_bind(port_spec) and any(p in port_spec for p in (":5432", ":26257")):
                    findings.append(_F("ZITADEL-DB-PUBLIC", "HIGH", "ZITADEL database port exposed publicly",
                                       f"Service '{svc.name}' exposes database port '{port_spec}' publicly", rcf, pln,
                                       "Bind CockroachDB/PostgreSQL to loopback or private network."))
            if svc.image and _is_zitadel(svc.name, svc.image):
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(_F("ZITADEL-IMG-UNPINNED", "MEDIUM", "Mutable or unpinned ZITADEL image tag",
                                       f"Service '{svc.name}' uses mutable image '{svc.image}'", rcf, svc.image_line,
                                       "Pin ZITADEL to >= v4.22.1 or @sha256 digest."))
                pv = parse_semver(tag) if tag else None
                if pv:
                    ver, is_pre = pv
                    if (4, 15, 2) <= ver <= (4, 20, 7) or (ver == (4, 20, 8) and is_pre):
                        findings.append(_F("ZITADEL-CVE-2026-155597", "CRITICAL", "ZITADEL cross-org user ID collision (CVE-2026-155597)",
                                           f"ZITADEL '{svc.image}' (4.15.2-4.20.7) is vulnerable to CVE-2026-155597 cross-org service user ID collision",
                                           rcf, svc.image_line, "Upgrade to ZITADEL >= 4.22.1 and audit duplicate user IDs.",
                                           cve="CVE-2026-155597"))
                    elif ver[0] == 4 and (ver < (4, 22, 1) or (ver == (4, 22, 1) and is_pre)):
                        findings.append(_F("ZITADEL-CVE-2026-155592", "HIGH", "ZITADEL project ID collision (CVE-2026-155592)",
                                           f"ZITADEL '{svc.image}' (< 4.22.1) is vulnerable to CVE-2026-155592 project ID collision",
                                           rcf, svc.image_line, "Upgrade to ZITADEL >= 4.22.1.", cve="CVE-2026-155592"))

    if "ZITADEL_MASTERKEY" in env_map:
        v, ln, fp = env_map["ZITADEL_MASTERKEY"]
        if len(v) < 32 or "MasterkeyNeedsToHave32Characters" in v or is_weak_secret(v):
            findings.append(_F("ZITADEL-WEAK-MASTERKEY", "CRITICAL", "Weak or default ZITADEL masterkey",
                               "ZITADEL_MASTERKEY is weak, short (<32 bytes), or uses the default example value",
                               fp, ln, "Generate a random 32-byte masterkey via a secret manager."))
    if "ZITADEL_TLS_ENABLED" in env_map and env_map["ZITADEL_TLS_ENABLED"][0].lower() in ("false", "0", "no"):
        _, ln, fp = env_map["ZITADEL_TLS_ENABLED"]
        findings.append(_F("ZITADEL-TLS-DISABLED", "HIGH", "ZITADEL native TLS disabled",
                           "ZITADEL_TLS_ENABLED=false disables native TLS", fp, ln,
                           "Set ZITADEL_TLS_ENABLED=true or enforce external TLS termination."))
    return findings
