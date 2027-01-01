"""Graylog offline hardening rules (CVE-2026-142307, CVE-2026-55867)."""
from __future__ import annotations

import re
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


def _F(rid: str, sev: str, msg: str, fp: str, ln: int, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=rid, message=msg, file=fp, line=ln, remediation=rem, cve=cve)

def _read_extra_kv(target_dir: Path, names: Tuple[str, ...]) -> Dict[str, Tuple[str, int, str]]:
    out: Dict[str, Tuple[str, int, str]] = {}
    for p in sorted(target_dir.rglob("*")):
        if p.is_file() and p.name in names:
            for k, (v, ln) in parse_env_file(p).items():
                out[k] = (v, ln, str(p))
    return out

AUX = ("mongo", "opensearch", "elasticsearch", "nginx", "traefik")


def _is_graylog(image: str) -> bool:
    low = image.lower()
    return "graylog" in low or not any(a in low for a in AUX)


def _parse_ver(tag: str):
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(-(?:rc|beta|alpha)[\w.-]*)?", tag, re.I)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)), bool(m.group(4))


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for ef in env_files:
        for k, (v, ln) in parse_env_file(ef).items():
            env_map[k] = (v, ln, str(ef))
    for k, tup in _read_extra_kv(target_dir, ("server.conf",)).items():
        env_map[k] = tup

    for cf in compose_files:
        for svc in parse_compose_services(cf):
            for k, (v, ln) in svc.env.items():
                env_map[k] = (v, ln, str(cf))
            if svc.privileged:
                findings.append(_F("DOCKER-PRIVILEGED", "CRITICAL", f"Service '{svc.name}' runs with privileged: true", str(cf), svc.privileged_line or svc.image_line, "Remove privileged: true."))
            for port_spec, pln in svc.ports:
                if is_public_bind(port_spec) and any(p in port_spec for p in (":27017", ":9200")):
                    findings.append(_F("GRAYLOG-BACKEND-PUBLIC", "HIGH", f"Service '{svc.name}' exposes MongoDB/OpenSearch port '{port_spec}' publicly", str(cf), pln, "Bind MongoDB (27017) and OpenSearch (9200) to internal networks only."))
            if svc.image and _is_graylog(svc.image):
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(_F("GRAYLOG-IMG-UNPINNED", "MEDIUM", f"Service '{svc.name}' uses mutable image '{svc.image}'", str(cf), svc.image_line, "Pin Graylog to a patched version tag or @sha256 digest."))
                elif not digest:
                    pv = _parse_ver(tag)
                    if pv:
                        ver, is_pre = pv
                        if ver <= (7, 2, 3) or (ver == (7, 2, 4) and is_pre):
                            findings.append(_F("GRAYLOG-CVE-2026-142307", "HIGH", f"Graylog '{svc.image}' (<= 7.2.3) is vulnerable to CVE-2026-142307 Data Node bulk endpoint authorization bypass", str(cf), svc.image_line, "Upgrade Graylog beyond 7.2.3 and restrict Data Node bulk APIs."))
                        if (6, 2, 0) <= ver < (6, 3, 12):
                            findings.append(_F("GRAYLOG-CVE-2026-55867", "HIGH", f"Graylog '{svc.image}' (6.2.0 to < 6.3.12) is affected by CVE-2026-55867", str(cf), svc.image_line, "Upgrade Graylog to >= 6.3.12."))

    for key in ("GRAYLOG_PASSWORD_SECRET", "password_secret"):
        if key in env_map:
            v, ln, fp = env_map[key]
            if len(v) < 16 or v.lower().startswith("somepassword") or is_weak_secret(v):
                findings.append(_F("GRAYLOG-WEAK-PASSWORD-SECRET", "CRITICAL", f"{key} is weak or uses a default placeholder", fp, ln, "Generate a >= 64-byte random password_secret."))
    for key in ("GRAYLOG_HTTP_ENABLE_TLS", "http_enable_tls"):
        if key in env_map and env_map[key][0].lower() in ("false", "0", "no"):
            _, ln, fp = env_map[key]
            findings.append(_F("GRAYLOG-TLS-DISABLED", "MEDIUM", f"{key} disables TLS on Graylog HTTP interface", fp, ln, "Enable http_enable_tls=true or front with a TLS reverse proxy."))
    return findings
