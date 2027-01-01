"""Webmin offline hardening rules (CVE-2026-156569, CVE-2026-102337)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

try:
    from src.engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_valid_digest, is_version_below, is_public_bind, rel_path,
    )
except ImportError:
    from engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_valid_digest, is_version_below, is_public_bind, rel_path,
    )


def _F(rid: str, sev: str, title: str, msg: str, fp: str, ln: int, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=title, message=msg, file=fp, line=ln, remediation=rem, cve=cve)


def _read_extra_kv(target_dir: Path, names: Tuple[str, ...]) -> Dict[str, Tuple[str, int, str]]:
    out: Dict[str, Tuple[str, int, str]] = {}
    for p in sorted(target_dir.rglob("*")):
        if p.is_file() and p.name in names:
            rp = rel_path(p, target_dir)
            for k, (v, ln) in parse_env_file(p).items():
                out[k.lower()] = (v, ln, rp)
    return out


def _is_webmin(svc_name: str, image: str) -> bool:
    return "webmin" in image.lower() or "webmin" in svc_name.lower()


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for ef in env_files:
        rp = rel_path(ef, target_dir)
        for k, (v, ln) in parse_env_file(ef).items():
            env_map[k] = (v, ln, rp)
    extra = _read_extra_kv(target_dir, ("miniserv.conf", "config"))

    for cf in compose_files:
        rcf = rel_path(cf, target_dir)
        for svc in parse_compose_services(cf):
            for k, (v, ln) in svc.env.items():
                env_map[k] = (v, ln, rcf)
            if svc.privileged:
                findings.append(_F("DOCKER-PRIVILEGED", "CRITICAL", "Privileged container mode enabled",
                                   f"Service '{svc.name}' runs with privileged: true", rcf, svc.privileged_line or svc.image_line,
                                   "Remove privileged: true and drop unnecessary Linux capabilities."))
            for port_spec, pln in svc.ports:
                if is_public_bind(port_spec) and any(p in port_spec for p in (":10000", ":5432", ":3306")):
                    findings.append(_F("WEBMIN-PUBLIC-PORT", "HIGH", "Webmin management or DB port exposed publicly",
                                       f"Service '{svc.name}' exposes sensitive port '{port_spec}' publicly", rcf, pln,
                                       "Bind management/DB ports to 127.0.0.1 or internal networks only."))
            if svc.image and _is_webmin(svc.name, svc.image):
                tag, digest = parse_image_ref(svc.image)
                valid_dig = is_valid_digest(digest)
                if not valid_dig and not re.search(r"\d+\.\d+", tag):
                    findings.append(_F("WEBMIN-IMG-UNPINNED", "MEDIUM", "Mutable or unpinned Webmin image tag",
                                       f"Service '{svc.name}' uses mutable image '{svc.image}'", rcf, svc.image_line,
                                       "Pin Webmin to >= 2.690 or an immutable @sha256 digest."))
                if tag and re.search(r"\d+\.\d+", tag):
                    if is_version_below(tag, (2, 690, 0)):
                        findings.append(_F("WEBMIN-CVE-2026-156569", "CRITICAL", "Webmin PAM root session bypass (CVE-2026-156569)",
                                           f"Webmin '{svc.image}' (< 2.690) is vulnerable to CVE-2026-156569 unauthenticated PAM root session bypass",
                                           rcf, svc.image_line, "Upgrade Webmin to 2.690+ or disable pam_conv=0 in miniserv.conf.",
                                           cve="CVE-2026-156569"))
                    if is_version_below(tag, (2, 652, 0)):
                        findings.append(_F("WEBMIN-CVE-2026-102337", "HIGH", "Webmin SSRF vulnerability (CVE-2026-102337)",
                                           f"Webmin '{svc.image}' (< 2.652) is vulnerable to CVE-2026-102337 SSRF",
                                           rcf, svc.image_line, "Upgrade Webmin to 2.690+.", cve="CVE-2026-102337"))

    if "WEBMIN_SSL" in env_map and env_map["WEBMIN_SSL"][0].lower() in ("0", "false", "no"):
        v, ln, fp = env_map["WEBMIN_SSL"]
        findings.append(_F("WEBMIN-TLS-DISABLED", "HIGH", "Webmin TLS disabled via environment",
                           f"WEBMIN_SSL={v} disables TLS on Webmin", fp, ln,
                           "Set WEBMIN_SSL=1 or enforce TLS at a trusted reverse proxy."))

    pam_conv = extra.get("pam_conv")
    pamany = extra.get("pamany")
    if pam_conv and pam_conv[0].strip() == "1" and pamany and pamany[0].strip():
        findings.append(_F("WEBMIN-PAM-ROOT-EXPOSURE", "CRITICAL", "Webmin PAM conversation root exposure",
                           f"miniserv.conf sets pam_conv=1 with pamany={pamany[0]} (CVE-2026-156569 trigger)",
                           pam_conv[2], pam_conv[1],
                           "Set pam_conv=0 or remove pamany, and upgrade to Webmin >= 2.690.",
                           cve="CVE-2026-156569"))
    if "ssl" in extra and extra["ssl"][0].strip() == "0":
        _, ln, fp = extra["ssl"]
        findings.append(_F("WEBMIN-MINISERV-NO-SSL", "HIGH", "miniserv.conf disables SSL",
                           "miniserv.conf sets ssl=0", fp, ln, "Enable ssl=1 in miniserv.conf."))
    return findings
