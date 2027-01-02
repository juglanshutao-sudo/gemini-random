"""Casdoor IAM offline security hardening rules (CVE-2026-52352)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from src.engine import (
    Finding,
    collect_config_files,
    is_mutable_tag,
    is_public_bind,
    is_version_below,
    is_weak_secret,
    parse_compose_services,
    parse_env_file,
    parse_image_ref,
    parse_ini_sections,
    parse_port_target,
    rel_path,
)

def _F(rid: str, sev: str, fp: str, ln: int, msg: str, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=rid, message=msg, file=fp, line=ln, remediation=rem, cve=cve)

MIN_SAFE_VERSION = (3, 128, 0)  # CVE-2026-52352 fixed in v3.128.0


def _is_casdoor(name: str, image: str) -> bool:
    low = f"{name} {image}".lower()
    return "casdoor" in low


def _merged_env(base_env: Dict[str, Tuple[str, str, int]], svc_env: Dict[str, Tuple[str, int]], svc_file: str) -> Dict[str, Tuple[str, str, int]]:
    out = dict(base_env)
    for k, (v, ln) in svc_env.items():
        out[k.lower()] = (v, svc_file, ln)
    return out


def audit_directory(root: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(root)
    base_env: Dict[str, Tuple[str, str, int]] = {}
    for ef in env_files:
        for k, (v, ln) in parse_env_file(ef).items():
            base_env[k.lower()] = (v, rel_path(ef, root), ln)
    for cf in sorted(root.rglob("app.conf")):
        if cf.name.lower() == "app.conf":
            sections = parse_ini_sections(cf)
            for sec_map in sections.values():
                for k, (v, ln) in sec_map.items():
                    base_env[k.lower()] = (v, rel_path(cf, root), ln)

    seen_target = False
    for cf in compose_files:
        rf = rel_path(cf, root)
        for svc in parse_compose_services(cf):
            if _is_casdoor(svc.name, svc.image):
                seen_target = True
                tag, digest = parse_image_ref(svc.image)
                if is_version_below(tag, MIN_SAFE_VERSION):
                    findings.append(_F(
                        "CASDOOR-CVE-2026-52352", "CRITICAL", rf, svc.image_line,
                        f"Casdoor image '{svc.image}' is below v3.128.0 (affected by CVE-2026-52352).",
                        "Upgrade Casdoor to >= v3.128.0.",
                        cve="CVE-2026-52352",
                    ))
                if is_mutable_tag(tag, digest):
                    findings.append(_F(
                        "CASDOOR-MUTABLE-TAG", "MEDIUM", rf, svc.image_line,
                        f"Casdoor image '{svc.image}' uses a mutable tag without @sha256.",
                        "Pin Casdoor to >= v3.128.0 and/or @sha256 digest.",
                    ))
                svc_env = _merged_env(base_env, svc.env, rf)
                _check_config(svc_env, findings)
            for port_spec, ln in svc.ports:
                if parse_port_target(port_spec) in (3306, 5432) and is_public_bind(port_spec):
                    findings.append(_F(
                        "CASDOOR-DB-PUBLIC", "HIGH", rf, ln,
                        f"Casdoor database port is publicly exposed ({port_spec}).",
                        "Remove public DB port publishing or bind strictly to 127.0.0.1.",
                    ))

    if not seen_target and base_env:
        _check_config(base_env, findings)
    return findings


def _check_config(cfg: Dict[str, Tuple[str, str, int]], findings: List[Finding]) -> None:
    if "runmode" in cfg:
        val, rf, ln = cfg["runmode"]
        if val.strip().lower() == "dev":
            findings.append(_F(
                "CASDOOR-DEV-MODE", "HIGH", rf, ln,
                "Casdoor runmode is set to 'dev', exposing debug routes and verbose errors.",
                "Set runmode = prod in conf/app.conf.",
            ))
    if "verificationsalt" in cfg:
        val, rf, ln = cfg["verificationsalt"]
        if is_weak_secret(val):
            findings.append(_F(
                "CASDOOR-WEAK-SALT", "HIGH", rf, ln,
                "Casdoor verificationSalt is weak or default.",
                "Configure a random 32+ character verificationSalt.",
            ))
