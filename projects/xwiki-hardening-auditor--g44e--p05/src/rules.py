"""XWiki offline hardening rules (CVE-2026-154961, CVE-2026-160938, CVE-2026-160912)."""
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


def _is_xwiki_vulnerable(tag: str) -> bool:
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(-(?:rc|beta|alpha)[\w.-]*)?", tag, re.I)
    if not m:
        return False
    ver = (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))
    is_pre = bool(m.group(4))
    if ver[0] < 16:
        return True
    if ver[0] == 16:
        return ver < (16, 10, 18) or (ver == (16, 10, 18) and is_pre)
    if ver[0] == 17:
        return ver < (17, 10, 9) or (ver == (17, 10, 9) and is_pre)
    if ver[0] == 18:
        return ver < (18, 4, 0) or (ver == (18, 4, 0) and is_pre)
    return False


def _audit_env_map(env: Dict[str, Tuple[str, int]], rel: str) -> List[Finding]:
    out: List[Finding] = []
    if "OIDC_AUTHENTICATOR_VERSION" in env:
        val, ln = env["OIDC_AUTHENTICATOR_VERSION"]
        m = re.search(r"(\d+)\.(\d+)\.(\d+)", val)
        if m and (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)) < (2, 26, 0):
            out.append(Finding(
                "XWIKI-OIDC-001", "CRITICAL", "XWiki OIDC Authenticator vulnerable to signature auth bypass",
                f"OIDC_AUTHENTICATOR_VERSION={val} is < 2.26.0 (CVE-2026-160938, CVSS 9.3).",
                rel, ln, "Upgrade XWiki OpenID Connect Authenticator to 2.26.0 or newer.",
                cve="CVE-2026-160938",
            ))
    if env.get("XWIKI_GUEST_REGISTER", ("", 0))[0].lower() in ("1", "true", "yes", "on"):
        out.append(Finding(
            "XWIKI-AUTH-001", "MEDIUM", "Public guest self-registration enabled",
            "XWIKI_GUEST_REGISTER=true expands unauthenticated/guest macro attack surface.",
            rel, env["XWIKI_GUEST_REGISTER"][1], "Set XWIKI_GUEST_REGISTER=false unless public signup is required.",
            cve="CVE-2026-154961",
        ))
    for key in ("DB_PASSWORD", "MYSQL_PASSWORD", "POSTGRES_PASSWORD", "XWIKI_DB_PASSWORD"):
        if key in env and is_weak_secret(env[key][0]):
            out.append(Finding(
                "XWIKI-SEC-001", "HIGH", f"Weak or default database credential in {key}",
                f"{key} uses a weak, short, or default secret.",
                rel, env[key][1], f"Rotate {key} to a random >=24-character secret.",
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
            if "xwiki" not in img and any(k in img for k in ("mysql", "mariadb", "postgres")):
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "XWIKI-NET-001", "HIGH", f"Database service '{svc.name}' exposed publicly",
                            f"Port mapping '{port_spec}' binds database service to a non-loopback address.",
                            rel, ln, "Remove public port mapping or bind strictly to 127.0.0.1.",
                        ))
                continue
            if "xwiki" in img or "xwiki" in svc.name.lower():
                tag, has_digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, has_digest):
                    findings.append(Finding(
                        "XWIKI-IMG-001", "HIGH", "Mutable or unpinned XWiki container image tag",
                        f"Service '{svc.name}' uses mutable tag '{tag}' without an @sha256 digest.",
                        rel, svc.image_line, "Pin XWiki to 16.10.18+, 17.10.9+, or 18.4.0+ with @sha256 digest.",
                        cve="CVE-2026-154961",
                    ))
                if _is_xwiki_vulnerable(tag):
                    findings.append(Finding(
                        "XWIKI-CVE-001", "CRITICAL", "XWiki vulnerable to AttachmentSelector Guest RCE & Jetty exposure",
                        f"Service '{svc.name}' runs vulnerable XWiki tag '{tag}' (CVE-2026-154961 CVSS 9.3, CVE-2026-160912).",
                        rel, svc.image_line, "Upgrade to XWiki 16.10.18+, 17.10.9+, or 18.4.0+.",
                        cve="CVE-2026-154961",
                    ))
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            "XWIKI-NET-002", "MEDIUM", "XWiki servlet port exposed publicly",
                            f"Service '{svc.name}' publishes '{port_spec}' on all interfaces.",
                            rel, ln, "Bind XWiki to 127.0.0.1 behind a hardened TLS reverse proxy.",
                            cve="CVE-2026-160912",
                        ))
                if svc.privileged:
                    findings.append(Finding(
                        "XWIKI-PRIV-001", "HIGH", "Privileged container enabled for XWiki",
                        f"Service '{svc.name}' sets privileged: true.",
                        rel, svc.privileged_line, "Remove privileged: true and run as non-root.",
                    ))
    return findings
