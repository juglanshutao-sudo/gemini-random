"""Invoice Ninja V2 offline security config audit rules (CVE-2026-82030 OAuth 2FA bypass, CVE-2026-153758)."""
from __future__ import annotations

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


def _audit_env_map(env: Dict[str, Tuple[str, int]], rel: str) -> List[Finding]:
    out: List[Finding] = []
    for ok in ("GOOGLE_CLIENT_ID", "MICROSOFT_CLIENT_ID", "APPLE_CLIENT_ID"):
        if ok in env and env[ok][0].strip() not in ("", "none", "disabled"):
            out.append(Finding("IN-CVE-2026-82030", "CRITICAL", f"OAuth provider '{ok}' configured (CVE-2026-82030 2FA Bypass)",
                               f"{ok} enables /api/v1/oauth_login, which bypasses 2FA in Invoice Ninja v5 through 5.14.3.",
                               rel, env[ok][1], "Disable OAuth providers and block POST /api/v1/oauth_login at reverse proxy.", cve="CVE-2026-82030"))
    if env.get("APP_DEBUG", ("", 0))[0].lower() in ("1", "true", "yes"):
        out.append(Finding("IN-DBG-001", "HIGH", "Laravel APP_DEBUG enabled in production",
                           "APP_DEBUG=true exposes Ignition debug pages and APP_KEY.", rel, env["APP_DEBUG"][1], "Set APP_DEBUG=false."))
    if env.get("REQUIRE_HTTPS", ("true", 0))[0].lower() in ("0", "false", "no"):
        out.append(Finding("IN-TLS-001", "HIGH", "REQUIRE_HTTPS disabled",
                           "REQUIRE_HTTPS=false allows plaintext transport of API tokens.", rel, env["REQUIRE_HTTPS"][1], "Set REQUIRE_HTTPS=true."))
    for key in ("APP_KEY", "DB_PASSWORD"):
        if key in env and is_weak_secret(env[key][0]):
            out.append(Finding("IN-SEC-001", "HIGH", f"Weak or default secret in {key}",
                               f"{key} uses a weak or low-entropy value.", rel, env[key][1], f"Generate a strong random {key}."))
    return out


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)
    for ef in env_files:
        findings.extend(_audit_env_map(parse_env_file(ef), ef.relative_to(target_dir).as_posix()))

    for cf in compose_files:
        rel = cf.relative_to(target_dir).as_posix()
        for svc in parse_compose_services(cf):
            img = svc.image.lower()
            if any(k in img for k in ("mysql", "mariadb", "postgres", "redis")):
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding("IN-NET-001", "HIGH", f"Database/Redis service '{svc.name}' exposed publicly",
                                                f"Port '{port_spec}' binds backend store publicly.", rel, ln, "Remove public DB/Redis port."))
                continue
            if "invoiceninja" in img or "invoiceninja" in svc.name.lower():
                tag, digest = parse_image_ref(svc.image)
                if is_mutable_tag(tag, digest):
                    findings.append(Finding("IN-IMG-001", "MEDIUM", "Unpinned or mutable Invoice Ninja image tag",
                                            f"Image '{svc.image}' uses mutable tag '{tag or 'none'}'.", rel, svc.image_line,
                                            "Pin Invoice Ninja to a specific audited release tag.", cve="CVE-2026-82030"))
                elif tag and is_version_below(tag, (5, 14, 4)):
                    findings.append(Finding("IN-CVE-2026-153758", "HIGH", "Invoice Ninja version within CVE-2026-82030 / CVE-2026-153758 window",
                                            f"Image '{svc.image}' (tag {tag}) is <= 5.14.3; requires proxy mitigation and RBAC hardening.",
                                            rel, svc.image_line, "Block /api/v1/oauth_login at reverse proxy and upgrade once >=5.14.4 ships.", cve="CVE-2026-153758"))
                findings.extend(_audit_env_map(svc.env, rel))
    return findings
