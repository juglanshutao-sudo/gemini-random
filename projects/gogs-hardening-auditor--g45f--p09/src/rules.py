"""Gogs offline hardening rules (CVE-2026-52799 private attachment auth bypass)."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

try:
    from src.engine import (
        Finding, collect_config_files, parse_env_file, parse_ini_sections, parse_compose_services,
        parse_image_ref, is_mutable_tag, is_version_below, is_weak_secret, is_public_bind, rel_path,
    )
except ImportError:
    from engine import (
        Finding, collect_config_files, parse_env_file, parse_ini_sections, parse_compose_services,
        parse_image_ref, is_mutable_tag, is_version_below, is_weak_secret, is_public_bind, rel_path,
    )


def _F(rid: str, sev: str, title: str, msg: str, fp: str, ln: int, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=title, message=msg, file=fp, line=ln, remediation=rem, cve=cve)


def _is_gogs(svc_name: str, image: str) -> bool:
    return "gogs" in image.lower() or "gogs" in svc_name.lower()


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for ef in env_files:
        rp = rel_path(ef, target_dir)
        for k, (v, ln) in parse_env_file(ef).items():
            env_map[k.upper()] = (v, ln, rp)

    # Section-aware app.ini parsing: REQUIRE_SIGNIN_VIEW in [service]/root, SECRET_KEY in [security]/root
    for p in sorted(target_dir.rglob("app.ini")):
        if p.is_file():
            rp = rel_path(p, target_dir)
            secs = parse_ini_sections(p)
            for sec_name in ("", "service"):
                if "require_signin_view" in secs.get(sec_name, {}):
                    v, ln = secs[sec_name]["require_signin_view"]
                    env_map["REQUIRE_SIGNIN_VIEW"] = (v, ln, rp)
            for sec_name in ("", "security"):
                if "secret_key" in secs.get(sec_name, {}):
                    v, ln = secs[sec_name]["secret_key"]
                    env_map["SECRET_KEY"] = (v, ln, rp)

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
                if is_public_bind(port_spec) and any(p in port_spec for p in (":5432", ":3306")):
                    findings.append(_F("GOGS-DB-PUBLIC", "HIGH", "Gogs database port exposed publicly",
                                       f"Service '{svc.name}' exposes DB port '{port_spec}' publicly", rcf, pln,
                                       "Bind database ports to loopback or private networks."))
            if svc.image and _is_gogs(svc.name, svc.image):
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(_F("GOGS-IMG-UNPINNED", "MEDIUM", "Mutable or unpinned Gogs image tag",
                                       f"Service '{svc.name}' uses mutable image '{svc.image}'", rcf, svc.image_line,
                                       "Pin Gogs to >= 0.14.3 or an immutable @sha256 digest."))
                if tag and is_version_below(tag, (0, 14, 3)):
                    findings.append(_F("GOGS-CVE-2026-52799", "CRITICAL", "Gogs unauthenticated private attachment download (CVE-2026-52799)",
                                       f"Gogs '{svc.image}' (< 0.14.3) is vulnerable to CVE-2026-52799 unauthenticated private attachment download",
                                       rcf, svc.image_line, "Upgrade Gogs to >= 0.14.3 and set REQUIRE_SIGNIN_VIEW=true.",
                                       cve="CVE-2026-52799"))

    if "REQUIRE_SIGNIN_VIEW" in env_map and env_map["REQUIRE_SIGNIN_VIEW"][0].lower() in ("false", "0", "no"):
        _, ln, fp = env_map["REQUIRE_SIGNIN_VIEW"]
        findings.append(_F("GOGS-REQUIRE-SIGNIN-FALSE", "HIGH", "Gogs unauthenticated viewing enabled",
                           "REQUIRE_SIGNIN_VIEW=false enables unauthenticated browsing and exposes CVE-2026-52799 on < 0.14.3",
                           fp, ln, "Set REQUIRE_SIGNIN_VIEW=true in app.ini [service].", cve="CVE-2026-52799"))
    if "SECRET_KEY" in env_map and is_weak_secret(env_map["SECRET_KEY"][0]):
        _, ln, fp = env_map["SECRET_KEY"]
        findings.append(_F("GOGS-WEAK-SECRET-KEY", "HIGH", "Weak Gogs SECRET_KEY configured",
                           "Weak or placeholder Gogs SECRET_KEY detected", fp, ln,
                           "Generate a >= 32-character random SECRET_KEY in app.ini [security]."))
    return findings
