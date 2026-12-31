"""Discourse offline hardening rules (CVE-2026-55674 CVSS 9.3, CVE-2026-53963)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

try:
    from src.engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, is_weak_secret, is_public_bind,
    )
except ImportError:
    from engine import (
        Finding, collect_config_files, parse_env_file, parse_compose_services,
        parse_image_ref, is_mutable_tag, is_weak_secret, is_public_bind,
    )


def _is_discourse_vulnerable(tag: str) -> bool:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(-(?:rc|beta|alpha)[\w.-]*)?", tag, re.I)
    if not m:
        return False
    ver = (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))
    is_pre = bool(m.group(4))
    if ver[0] < 2026:
        return True
    if ver[0] == 2026:
        if ver[1] == 0:
            return True
        if ver[1] == 1:
            return ver < (2026, 1, 6) or (ver == (2026, 1, 6) and is_pre)
        if ver[1] in (2, 3, 4):
            return True
        if ver[1] == 5:
            return ver < (2026, 5, 2) or (ver == (2026, 5, 2) and is_pre)
        if ver[1] == 6:
            return ver < (2026, 6, 1) or (ver == (2026, 6, 1) and is_pre)
        return False
    return False


def _audit_env_map(env: Dict[str, Tuple[str, int]], rel: str) -> List[Finding]:
    out: List[Finding] = []
    if env.get("DISCOURSE_FORCE_HTTPS", ("", 0))[0].lower() in ("0", "false", "no", "off"):
        out.append(Finding(
            "DISC-TLS-001", "MEDIUM", "DISCOURSE_FORCE_HTTPS disabled",
            "DISCOURSE_FORCE_HTTPS=false weakens cookie security and HSTS protection.",
            rel, env["DISCOURSE_FORCE_HTTPS"][1], "Set DISCOURSE_FORCE_HTTPS=true in production.",
        ))
    if env.get("DISCOURSE_ENABLE_CSP", ("", 0))[0].lower() in ("0", "false", "no", "off"):
        out.append(Finding(
            "DISC-CSP-001", "HIGH", "Content Security Policy disabled on Discourse",
            "DISCOURSE_ENABLE_CSP=false removes defense-in-depth against XSS (CVE-2026-53963).",
            rel, env["DISCOURSE_ENABLE_CSP"][1], "Enable Content Security Policy (DISCOURSE_ENABLE_CSP=true).",
            cve="CVE-2026-53963",
        ))
    for key in ("DISCOURSE_DB_PASSWORD", "DISCOURSE_SMTP_PASSWORD", "SECRET_KEY_BASE"):
        if key in env and is_weak_secret(env[key][0]):
            out.append(Finding(
                "DISC-SEC-001", "HIGH", f"Weak or default secret in {key}",
                f"{key} uses a weak, short, or default secret.",
                rel, env[key][1], f"Rotate {key} to a cryptographically random >=32-character secret.",
            ))
    return out


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    for ef in env_files:
        findings.extend(_audit_env_map(parse_env_file(ef), ef.relative_to(target_dir).as_posix()))

    for cf in compose_files:
        rel = cf.relative_to(target_dir).as_posix()
        for svc in parse_compose_services(cf):
            findings.extend(_audit_env_map(svc.env, rel))
            img = svc.image.lower()
            if "discourse" not in img and any(k in img for k in ("postgres", "redis")):
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "DISC-NET-001", "HIGH", f"Backend service '{svc.name}' exposed publicly",
                            f"Port mapping '{port_spec}' binds backend service to a non-loopback address.",
                            rel, ln, "Bind database/cache strictly to internal network or 127.0.0.1.",
                        ))
                continue
            if "discourse" in img or "discourse" in svc.name.lower():
                tag, has_digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, has_digest):
                    findings.append(Finding(
                        "DISC-IMG-001", "HIGH", "Mutable or unpinned Discourse container image tag",
                        f"Service '{svc.name}' uses mutable tag '{tag}' without an @sha256 digest.",
                        rel, svc.image_line, "Pin Discourse to 2026.1.6+, 2026.5.2+, 2026.6.1+, or 2026.7.0+ with @sha256 digest.",
                        cve="CVE-2026-55674",
                    ))
                if _is_discourse_vulnerable(tag):
                    findings.append(Finding(
                        "DISC-CVE-001", "CRITICAL", "Discourse vulnerable to Unauthenticated Cookie HTML Injection / CSP Bypass",
                        f"Service '{svc.name}' runs vulnerable Discourse tag '{tag}' (CVE-2026-55674 CVSS 9.3, CVE-2026-53963).",
                        rel, svc.image_line, "Upgrade Discourse to 2026.1.6+, 2026.5.2+, 2026.6.1+, or 2026.7.0+.",
                        cve="CVE-2026-55674",
                    ))
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "DISC-NET-002", "MEDIUM", "Discourse application port exposed publicly",
                            f"Service '{svc.name}' publishes '{port_spec}' on all interfaces.",
                            rel, ln, "Bind Discourse to 127.0.0.1 behind a hardened TLS reverse proxy.",
                        ))
                if svc.privileged:
                    findings.append(Finding(
                        "DISC-PRIV-001", "HIGH", "Privileged container enabled for Discourse",
                        f"Service '{svc.name}' sets privileged: true.",
                        rel, svc.privileged_line, "Remove privileged: true.",
                    ))
    return findings
