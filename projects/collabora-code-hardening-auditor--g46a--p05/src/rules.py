"""Collabora Online Built-in CODE Server offline hardening rules (CVE-2026-110447 CISA KEV)."""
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


def _is_collabora(name: str, image: str) -> bool:
    low = f"{name} {image}".lower()
    return any(tok in low for tok in ("collabora", "richdocumentscode", "code-server"))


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
                                   "Remove privileged: true and grant only required capabilities."))
            for port_spec, pln in svc.ports:
                if is_public_bind(port_spec) and ":9980" in port_spec:
                    findings.append(_F("COLLABORA-PORT-9980-PUBLIC", "HIGH", "Collabora CODE port 9980 exposed publicly",
                                       f"Service '{svc.name}' exposes Collabora port '{port_spec}' directly", rcf, pln,
                                       "Bind port 9980 to 127.0.0.1 and front with a TLS reverse proxy."))
            if svc.image and _is_collabora(svc.name, svc.image):
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(_F("COLLABORA-IMG-UNPINNED", "MEDIUM", "Mutable Collabora CODE image tag",
                                       f"Service '{svc.name}' uses mutable image '{svc.image}'", rcf, svc.image_line,
                                       "Pin Collabora CODE / richdocumentscode to >= 26.4.303 or @sha256 digest."))
                if tag and is_version_below(tag, (26, 4, 303)):
                    findings.append(_F("COLLABORA-CVE-2026-110447", "CRITICAL", "Collabora Built-in CODE OS command injection (CVE-2026-110447, CISA KEV)",
                                       f"Collabora CODE '{svc.image}' (< 26.4.303) is vulnerable to CISA KEV CVE-2026-110447 OS command injection",
                                       rcf, svc.image_line, "Upgrade richdocumentscode / Collabora CODE to >= 26.4.303 immediately.",
                                       cve="CVE-2026-110447"))

    if "EXTRA_PARAMS" in env_map and "--o:ssl.enable=false" in env_map["EXTRA_PARAMS"][0].lower() and "--o:ssl.termination=true" not in env_map["EXTRA_PARAMS"][0].lower():
        _, ln, fp = env_map["EXTRA_PARAMS"]
        findings.append(_F("COLLABORA-TLS-DISABLED", "HIGH", "Collabora SSL disabled without proxy termination flag",
                           "EXTRA_PARAMS disables ssl.enable without ssl.termination=true", fp, ln,
                           "Enable SSL or explicitly set --o:ssl.termination=true behind a TLS proxy."))
    if "PASSWORD" in env_map and is_weak_secret(env_map["PASSWORD"][0]):
        _, ln, fp = env_map["PASSWORD"]
        findings.append(_F("COLLABORA-WEAK-ADMIN-PASS", "HIGH", "Weak Collabora admin console PASSWORD",
                           "Weak or placeholder Collabora admin PASSWORD detected", fp, ln,
                           "Set a >= 16-character random admin password."))
    return findings
