"""ZITADEL offline hardening rules (CVE-2026-155597, CVE-2026-155592)."""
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

AUX = ("postgres", "cockroach", "redis", "nginx", "traefik", "caddy")


def _is_zitadel(image: str) -> bool:
    low = image.lower()
    return "zitadel" in low or not any(a in low for a in AUX)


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

    for cf in compose_files:
        for svc in parse_compose_services(cf):
            for k, (v, ln) in svc.env.items():
                env_map[k] = (v, ln, str(cf))
            if svc.privileged:
                findings.append(_F("DOCKER-PRIVILEGED", "CRITICAL", f"Service '{svc.name}' runs with privileged: true", str(cf), svc.privileged_line or svc.image_line, "Remove privileged: true."))
            for port_spec, pln in svc.ports:
                if is_public_bind(port_spec) and any(p in port_spec for p in (":5432", ":26257")):
                    findings.append(_F("ZITADEL-DB-PUBLIC", "HIGH", f"Service '{svc.name}' exposes database port '{port_spec}' publicly", str(cf), pln, "Bind CockroachDB/PostgreSQL to loopback or private network."))
            if svc.image and _is_zitadel(svc.image):
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(_F("ZITADEL-IMG-UNPINNED", "MEDIUM", f"Service '{svc.name}' uses mutable image '{svc.image}'", str(cf), svc.image_line, "Pin ZITADEL to >= v4.22.1 or @sha256 digest."))
                elif not digest:
                    pv = _parse_ver(tag)
                    if pv:
                        ver, is_pre = pv
                        if (4, 15, 2) <= ver <= (4, 20, 7) or (ver == (4, 20, 8) and is_pre):
                            findings.append(_F("ZITADEL-CVE-2026-155597", "CRITICAL", f"ZITADEL '{svc.image}' (4.15.2-4.20.7) is vulnerable to CVE-2026-155597 cross-org service user ID collision", str(cf), svc.image_line, "Upgrade to ZITADEL >= 4.22.1 and audit duplicate user IDs."))
                        elif ver[0] == 4 and (ver < (4, 22, 1) or (ver == (4, 22, 1) and is_pre)):
                            findings.append(_F("ZITADEL-CVE-2026-155592", "HIGH", f"ZITADEL '{svc.image}' (< 4.22.1) is vulnerable to CVE-2026-155592 project ID collision", str(cf), svc.image_line, "Upgrade to ZITADEL >= 4.22.1."))

    if "ZITADEL_MASTERKEY" in env_map:
        v, ln, fp = env_map["ZITADEL_MASTERKEY"]
        if len(v) < 32 or "MasterkeyNeedsToHave32Characters" in v or is_weak_secret(v):
            findings.append(_F("ZITADEL-WEAK-MASTERKEY", "CRITICAL", "ZITADEL_MASTERKEY is weak, short (<32 bytes), or uses the default example value", fp, ln, "Generate a random 32-byte masterkey via a secret manager."))
    if "ZITADEL_TLS_ENABLED" in env_map and env_map["ZITADEL_TLS_ENABLED"][0].lower() in ("false", "0", "no"):
        _, ln, fp = env_map["ZITADEL_TLS_ENABLED"]
        findings.append(_F("ZITADEL-TLS-DISABLED", "HIGH", "ZITADEL_TLS_ENABLED=false disables native TLS", fp, ln, "Set ZITADEL_TLS_ENABLED=true or enforce external TLS termination."))
    return findings
