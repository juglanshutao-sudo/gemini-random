"""Xen Orchestra offline hardening rules (CVE-2026-133469 CISA KEV)."""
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


def _is_xo_vulnerable(tag: str) -> bool:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(-(?:rc|beta|alpha)[\w.-]*)?", tag, re.I)
    if not m:
        return False
    ver = (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))
    is_pre = bool(m.group(4))
    if ver[0] < 6:
        return True
    if ver[0] == 6 and ver[1] < 9:
        return True
    if ver[0] == 6 and ver[1] == 9:
        return ver < (6, 9, 2) or (ver == (6, 9, 2) and is_pre)
    if ver[0] == 6 and ver[1] == 10:
        return ver < (6, 10, 1) or (ver == (6, 10, 1) and is_pre)
    return False


def _audit_env_map(env: Dict[str, Tuple[str, int]], rel: str) -> List[Finding]:
    out: List[Finding] = []
    if env.get("XO_ALLOW_INSECURE_HTTP", ("", 0))[0].lower() in ("1", "true", "yes", "on"):
        out.append(Finding(
            "XO-TLS-001", "MEDIUM", "Plaintext HTTP management enabled on Xen Orchestra",
            "XO_ALLOW_INSECURE_HTTP=true exposes session cookies over plaintext HTTP.",
            rel, env["XO_ALLOW_INSECURE_HTTP"][1], "Disable plaintext HTTP and enforce HTTPS.",
        ))
    for key in ("XO_ADMIN_PASSWORD", "REDIS_PASSWORD", "XO_COOKIE_SECRET"):
        if key in env and is_weak_secret(env[key][0]):
            out.append(Finding(
                "XO-SEC-001", "HIGH", f"Weak or default secret in {key}",
                f"{key} uses a weak or default secret.",
                rel, env[key][1], f"Rotate {key} to a >=24-character random secret.",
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
            name_img = f"{svc.name} {svc.image}".lower()
            if not any(k in name_img for k in ("xen-orchestra", "xo-server")) and "redis" in svc.image.lower():
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "XO-NET-001", "HIGH", f"Redis service '{svc.name}' exposed publicly",
                            f"Port mapping '{port_spec}' binds Redis to a non-loopback address.",
                            rel, ln, "Bind Redis strictly to internal bridge or 127.0.0.1.",
                        ))
                continue
            if any(k in name_img for k in ("xen-orchestra", "xo-server")):
                tag, has_digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, has_digest):
                    findings.append(Finding(
                        "XO-IMG-001", "HIGH", "Mutable or unpinned Xen Orchestra image tag",
                        f"Service '{svc.name}' uses mutable tag '{tag}' without an @sha256 digest.",
                        rel, svc.image_line, "Pin Xen Orchestra to 6.9.2+ or 6.10.1+ with @sha256 digest.",
                        cve="CVE-2026-133469",
                    ))
                if _is_xo_vulnerable(tag):
                    findings.append(Finding(
                        "XO-CVE-001", "CRITICAL", "Xen Orchestra vulnerable to Empty JSON Token Auth Bypass (CISA KEV)",
                        f"Service '{svc.name}' runs vulnerable tag '{tag}' (CVE-2026-133469, actively exploited admin bypass).",
                        rel, svc.image_line, "Upgrade to Xen Orchestra 6.9.2 or 6.10.1+ and rotate all active sessions.",
                        cve="CVE-2026-133469",
                    ))
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "XO-NET-002", "HIGH", "Xen Orchestra hypervisor management UI exposed publicly",
                            f"Service '{svc.name}' publishes '{port_spec}' on all interfaces.",
                            rel, ln, "Restrict Xen Orchestra to management VPN or 127.0.0.1 behind mTLS/SSO proxy.",
                            cve="CVE-2026-133469",
                        ))
                if svc.privileged:
                    findings.append(Finding(
                        "XO-PRIV-001", "HIGH", "Privileged container enabled for Xen Orchestra",
                        f"Service '{svc.name}' sets privileged: true.",
                        rel, svc.privileged_line, "Remove privileged: true.",
                    ))
    return findings
