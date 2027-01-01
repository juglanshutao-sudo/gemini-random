"""Casdoor IAM offline hardening rules (CVE-2026-52352)."""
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


def _is_casdoor(name: str, image: str) -> bool:
    return "casdoor" in f"{name} {image}".lower()


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for ef in env_files:
        rp = rel_path(ef, target_dir)
        for k, (v, ln) in parse_env_file(ef).items():
            env_map[k.lower()] = (v, ln, rp)
    for p in sorted(target_dir.rglob("app.conf")):
        if p.is_file():
            rp = rel_path(p, target_dir)
            for k, (v, ln) in parse_env_file(p).items():
                env_map[k.lower()] = (v, ln, rp)

    for cf in compose_files:
        rcf = rel_path(cf, target_dir)
        for svc in parse_compose_services(cf):
            for k, (v, ln) in svc.env.items():
                env_map[k.lower()] = (v, ln, rcf)
            if svc.privileged:
                findings.append(_F("DOCKER-PRIVILEGED", "CRITICAL", "Privileged container mode enabled",
                                   f"Service '{svc.name}' runs with privileged: true", rcf, svc.privileged_line or svc.image_line,
                                   "Remove privileged: true."))
            for port_spec, pln in svc.ports:
                if is_public_bind(port_spec) and any(p in port_spec for p in (":3306", ":5432")):
                    findings.append(_F("CASDOOR-DB-PUBLIC", "HIGH", "Casdoor database port exposed publicly",
                                       f"Service '{svc.name}' exposes database port '{port_spec}' publicly", rcf, pln,
                                       "Bind MySQL/PostgreSQL to internal Docker networks or 127.0.0.1."))
            if svc.image and _is_casdoor(svc.name, svc.image):
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(_F("CASDOOR-IMG-UNPINNED", "MEDIUM", "Mutable Casdoor image tag",
                                       f"Service '{svc.name}' uses mutable image '{svc.image}'", rcf, svc.image_line,
                                       "Pin Casdoor to >= v3.128.0 or @sha256 digest."))
                if tag and is_version_below(tag, (3, 128, 0)):
                    findings.append(_F("CASDOOR-CVE-2026-52352", "HIGH", "Casdoor vulnerability fixed in v3.128.0 (CVE-2026-52352)",
                                       f"Casdoor '{svc.image}' (< 3.128.0) is affected by CVE-2026-52352",
                                       rcf, svc.image_line, "Upgrade Casdoor to >= v3.128.0.", cve="CVE-2026-52352"))

    if "runmode" in env_map and env_map["runmode"][0].lower() == "dev":
        _, ln, fp = env_map["runmode"]
        findings.append(_F("CASDOOR-DEV-MODE", "HIGH", "Casdoor running in dev mode",
                           "app.conf sets runmode=dev in deployment", fp, ln, "Set runmode=prod for production deployments."))
    if "verificationsalt" in env_map and is_weak_secret(env_map["verificationsalt"][0]):
        _, ln, fp = env_map["verificationsalt"]
        findings.append(_F("CASDOOR-WEAK-SALT", "HIGH", "Weak Casdoor verificationSalt",
                           "Weak or short verificationSalt configured", fp, ln, "Generate a >= 24-character random verificationSalt."))
    return findings
