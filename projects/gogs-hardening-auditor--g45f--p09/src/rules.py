"""Gogs offline hardening rules (CVE-2026-52799 private attachment auth bypass)."""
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

AUX = ("postgres", "mysql", "mariadb", "redis", "nginx", "caddy")


def _is_gogs(image: str) -> bool:
    low = image.lower()
    return "gogs" in low or not any(a in low for a in AUX)


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for ef in env_files:
        for k, (v, ln) in parse_env_file(ef).items():
            env_map[k.upper()] = (v, ln, str(ef))
    for k, tup in _read_extra_kv(target_dir, ("app.ini",)).items():
        env_map[k.upper()] = tup

    for cf in compose_files:
        for svc in parse_compose_services(cf):
            for k, (v, ln) in svc.env.items():
                env_map[k.upper()] = (v, ln, str(cf))
            if svc.privileged:
                findings.append(_F("DOCKER-PRIVILEGED", "CRITICAL", f"Service '{svc.name}' runs with privileged: true", str(cf), svc.privileged_line or svc.image_line, "Remove privileged: true."))
            for port_spec, pln in svc.ports:
                if is_public_bind(port_spec) and any(p in port_spec for p in (":5432", ":3306")):
                    findings.append(_F("GOGS-DB-PUBLIC", "HIGH", f"Service '{svc.name}' exposes DB port '{port_spec}' publicly", str(cf), pln, "Bind database ports to loopback or private networks."))
            if svc.image and _is_gogs(svc.image):
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(_F("GOGS-IMG-UNPINNED", "MEDIUM", f"Service '{svc.name}' uses mutable image '{svc.image}'", str(cf), svc.image_line, "Pin Gogs to >= 0.14.3 or an immutable @sha256 digest."))
                elif not digest and is_version_below(tag, (0, 14, 3)):
                    findings.append(_F("GOGS-CVE-2026-52799", "CRITICAL", f"Gogs '{svc.image}' (< 0.14.3) is vulnerable to CVE-2026-52799 unauthenticated private attachment download", str(cf), svc.image_line, "Upgrade Gogs to >= 0.14.3 and set REQUIRE_SIGNIN_VIEW=true."))

    if "REQUIRE_SIGNIN_VIEW" in env_map and env_map["REQUIRE_SIGNIN_VIEW"][0].lower() in ("false", "0", "no"):
        _, ln, fp = env_map["REQUIRE_SIGNIN_VIEW"]
        findings.append(_F("GOGS-REQUIRE-SIGNIN-FALSE", "HIGH", "REQUIRE_SIGNIN_VIEW=false enables unauthenticated browsing and exposes CVE-2026-52799 on < 0.14.3", fp, ln, "Set REQUIRE_SIGNIN_VIEW=true in app.ini [service]."))
    if "SECRET_KEY" in env_map and is_weak_secret(env_map["SECRET_KEY"][0]):
        _, ln, fp = env_map["SECRET_KEY"]
        findings.append(_F("GOGS-WEAK-SECRET-KEY", "HIGH", "Weak or placeholder Gogs SECRET_KEY detected", fp, ln, "Generate a >= 32-character random SECRET_KEY in app.ini [security]."))
    return findings
