"""Collabora Online Built-in CODE Server offline security hardening rules (CVE-2026-110447)."""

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
    parse_port_target,
    rel_path,
)

def _F(rid: str, sev: str, fp: str, ln: int, msg: str, rem: str, cve: str | None = None) -> Finding:
    return Finding(rule_id=rid, severity=sev, title=rid, message=msg, file=fp, line=ln, remediation=rem, cve=cve)

MIN_SAFE_VERSION = (26, 4, 303)  # CVE-2026-110447 fixed in >= 26.4.303


def _is_collabora(name: str, image: str) -> bool:
    low = f"{name} {image}".lower()
    return any(tok in low for tok in ("collabora", "richdocumentscode", "coolwsd"))


def _merged_env(global_env: Dict[str, Tuple[str, str, int]], svc_env: Dict[str, Tuple[str, int]], svc_file: str) -> Dict[str, Tuple[str, str, int]]:
    out = dict(global_env)
    for k, (v, ln) in svc_env.items():
        out[k.upper()] = (v, svc_file, ln)
    return out


def audit_directory(root: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(root)
    global_env: Dict[str, Tuple[str, str, int]] = {}
    for ef in env_files:
        for k, (v, ln) in parse_env_file(ef).items():
            global_env[k.upper()] = (v, rel_path(ef, root), ln)

    seen_target_svc = False
    for cf in compose_files:
        rf = rel_path(cf, root)
        for svc in parse_compose_services(cf):
            is_target = _is_collabora(svc.name, svc.image)
            if is_target:
                seen_target_svc = True
                tag, digest = parse_image_ref(svc.image)
                if is_version_below(tag, MIN_SAFE_VERSION):
                    findings.append(_F(
                        "COLLABORA-CVE-2026-110447", "CRITICAL", rf, svc.image_line,
                        f"Collabora CODE image '{svc.image}' is below 26.4.303 (vulnerable to CISA KEV CVE-2026-110447 OS command injection).",
                        "Upgrade Collabora Online / CODE image to >= 26.4.303.",
                        cve="CVE-2026-110447",
                    ))
                if is_mutable_tag(tag, digest):
                    findings.append(_F(
                        "COLLABORA-MUTABLE-TAG", "MEDIUM", rf, svc.image_line,
                        f"Collabora image '{svc.image}' uses a mutable tag without a pinned @sha256 digest.",
                        "Pin to a fixed release >= 26.4.303 and/or @sha256 digest.",
                    ))
                svc_env = _merged_env(global_env, svc.env, rf)
                _check_env(svc_env, findings)
            if svc.privileged:
                findings.append(_F(
                    "COLLABORA-PRIVILEGED", "HIGH", rf, svc.privileged_line,
                    f"Service '{svc.name}' runs with privileged: true.",
                    "Remove privileged: true and drop unnecessary Linux capabilities.",
                ))
            for port_spec, ln in svc.ports:
                if parse_port_target(port_spec) == 9980 and is_public_bind(port_spec):
                    findings.append(_F(
                        "COLLABORA-PORT-9980-PUBLIC", "HIGH", rf, ln,
                        f"Collabora WOPI port 9980 is published on a public interface ({port_spec}).",
                        "Bind Collabora port 9980 to 127.0.0.1 or place behind an authenticated reverse proxy.",
                    ))

    if not seen_target_svc and global_env:
        _check_env(global_env, findings)
    return findings


def _check_env(env_map: Dict[str, Tuple[str, str, int]], findings: List[Finding]) -> None:
    if "EXTRA_PARAMS" in env_map:
        val, rf, ln = env_map["EXTRA_PARAMS"]
        low = val.lower()
        if "--o:ssl.enable=false" in low and "--o:ssl.termination=true" not in low:
            findings.append(_F(
                "COLLABORA-SSL-DISABLED", "HIGH", rf, ln,
                "Collabora EXTRA_PARAMS disables SSL without declaring TLS termination.",
                "Enable SSL or set --o:ssl.termination=true behind a verified TLS reverse proxy.",
            ))
    if "PASSWORD" in env_map:
        val, rf, ln = env_map["PASSWORD"]
        if is_weak_secret(val):
            findings.append(_F(
                "COLLABORA-WEAK-ADMIN-PASS", "HIGH", rf, ln,
                "Weak or default Collabora admin console PASSWORD detected.",
                "Use a high-entropy random password (>= 16 chars) injected via Docker secrets.",
            ))
