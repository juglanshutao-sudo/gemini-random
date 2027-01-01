"""Graylog offline hardening rules (CVE-2026-142307, CVE-2026-55867)."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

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


def _read_extra_kv(target_dir: Path, names: Tuple[str, ...]) -> Dict[str, Tuple[str, int, str]]:
    out: Dict[str, Tuple[str, int, str]] = {}
    for p in sorted(target_dir.rglob("*")):
        if p.is_file() and p.name in names:
            rp = rel_path(p, target_dir)
            for k, (v, ln) in parse_env_file(p).items():
                out[k.lower()] = (v, ln, rp)
    return out


def _is_graylog(svc_name: str, image: str) -> bool:
    return "graylog" in image.lower() or "graylog" in svc_name.lower()


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for ef in env_files:
        rp = rel_path(ef, target_dir)
        for k, (v, ln) in parse_env_file(ef).items():
            env_map[k.lower()] = (v, ln, rp)
    for k, tup in _read_extra_kv(target_dir, ("server.conf",)).items():
        env_map[k.lower()] = tup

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
                if is_public_bind(port_spec) and any(p in port_spec for p in (":27017", ":9200")):
                    findings.append(_F("GRAYLOG-BACKEND-PUBLIC", "HIGH", "Graylog MongoDB/OpenSearch backend port exposed publicly",
                                       f"Service '{svc.name}' exposes MongoDB/OpenSearch port '{port_spec}' publicly", rcf, pln,
                                       "Bind MongoDB (27017) and OpenSearch (9200) to internal networks only."))
            if svc.image and _is_graylog(svc.name, svc.image):
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(_F("GRAYLOG-IMG-UNPINNED", "MEDIUM", "Mutable or unpinned Graylog image tag",
                                       f"Service '{svc.name}' uses mutable image '{svc.image}'", rcf, svc.image_line,
                                       "Pin Graylog to a patched version tag or @sha256 digest."))
                pv = parse_semver(tag) if tag else None
                if pv:
                    ver, is_pre = pv
                    if ver <= (7, 2, 3) or (ver == (7, 2, 4) and is_pre):
                        findings.append(_F("GRAYLOG-CVE-2026-142307", "HIGH", "Graylog Data Node bulk endpoint authorization bypass (CVE-2026-142307)",
                                           f"Graylog '{svc.image}' (<= 7.2.3) is vulnerable to CVE-2026-142307 Data Node bulk endpoint authorization bypass",
                                           rcf, svc.image_line, "Upgrade Graylog beyond 7.2.3 and restrict Data Node bulk APIs.",
                                           cve="CVE-2026-142307"))
                    if (6, 2, 0) <= ver < (6, 3, 12) or (ver == (6, 3, 12) and is_pre):
                        findings.append(_F("GRAYLOG-CVE-2026-55867", "HIGH", "Graylog 6.2/6.3 security issue (CVE-2026-55867)",
                                           f"Graylog '{svc.image}' (6.2.0 to < 6.3.12) is affected by CVE-2026-55867",
                                           rcf, svc.image_line, "Upgrade Graylog to >= 6.3.12.", cve="CVE-2026-55867"))

    for key in ("graylog_password_secret", "password_secret"):
        if key in env_map:
            v, ln, fp = env_map[key]
            if len(v) < 16 or v.lower().startswith("somepassword") or is_weak_secret(v):
                findings.append(_F("GRAYLOG-WEAK-PASSWORD-SECRET", "CRITICAL", "Weak or placeholder Graylog password_secret",
                                   f"{key} is weak or uses a default placeholder", fp, ln,
                                   "Generate a >= 64-byte random password_secret."))
    for key in ("graylog_http_enable_tls", "http_enable_tls"):
        if key in env_map and env_map[key][0].lower() in ("false", "0", "no"):
            _, ln, fp = env_map[key]
            findings.append(_F("GRAYLOG-TLS-DISABLED", "MEDIUM", "Graylog HTTP TLS disabled",
                               f"{key} disables TLS on Graylog HTTP interface", fp, ln,
                               "Enable http_enable_tls=true or front with a TLS reverse proxy."))
    return findings
