"""Invoice Ninja offline security config audit rules (CVE-2026-82030 OAuth 2FA bypass, CVE-2026-153758)."""
from __future__ import annotations

from pathlib import Path
from typing import List

try:
    from src.engine import (
        Finding,
        collect_config_files,
        parse_env_file,
        parse_compose_services,
        parse_image_tag,
        is_version_below,
        is_weak_secret,
        is_public_bind,
    )
except ImportError:
    from engine import (
        Finding,
        collect_config_files,
        parse_env_file,
        parse_compose_services,
        parse_image_tag,
        is_version_below,
        is_weak_secret,
        is_public_bind,
    )


def audit_directory(target_dir: Path) -> List[Finding]:
    findings: List[Finding] = []
    compose_files, env_files = collect_config_files(target_dir)

    for ef in env_files:
        env = parse_env_file(ef)
        rel = str(ef.relative_to(target_dir))
        oauth_keys = ("GOOGLE_CLIENT_ID", "MICROSOFT_CLIENT_ID", "APPLE_CLIENT_ID")
        for ok in oauth_keys:
            if ok in env and env[ok][0].strip() not in ("", "none", "disabled"):
                findings.append(Finding(
                    rule_id="IN-CVE-2026-82030",
                    severity="CRITICAL",
                    title=f"OAuth provider '{ok}' configured (CVE-2026-82030 2FA Bypass)",
                    message=f"{ok} enables /api/v1/oauth_login, which bypasses 2FA in Invoice Ninja v5 through 5.14.3 (CVSS 9.1).",
                    file=rel,
                    line=env[ok][1],
                    remediation="Remove OAuth client credentials and block POST /api/v1/oauth_login at reverse proxy until vendor fix ships.",
                    cve="CVE-2026-82030",
                ))
        if env.get("APP_DEBUG", ("", 0))[0].lower() in ("1", "true", "yes"):
            findings.append(Finding(
                rule_id="IN-DBG-001",
                severity="HIGH",
                title="Laravel APP_DEBUG enabled in production",
                message="APP_DEBUG=true exposes Ignition debug pages, environment variables, and APP_KEY.",
                file=rel,
                line=env["APP_DEBUG"][1],
                remediation="Set APP_DEBUG=false in production.",
            ))
        if env.get("REQUIRE_HTTPS", ("true", 0))[0].lower() in ("0", "false", "no"):
            findings.append(Finding(
                rule_id="IN-TLS-001",
                severity="HIGH",
                title="REQUIRE_HTTPS disabled",
                message="REQUIRE_HTTPS=false allows insecure plaintext transport of API tokens and invoices.",
                file=rel,
                line=env["REQUIRE_HTTPS"][1],
                remediation="Set REQUIRE_HTTPS=true.",
            ))
        for key in ("APP_KEY", "DB_PASSWORD"):
            if key in env and is_weak_secret(env[key][0]):
                findings.append(Finding(
                    rule_id="IN-SEC-001",
                    severity="HIGH",
                    title=f"Weak or default secret in {key}",
                    message=f"{key} uses a weak or placeholder value.",
                    file=rel,
                    line=env[key][1],
                    remediation=f"Generate a strong random {key} (e.g., php artisan key:generate).",
                ))

    for cf in compose_files:
        services = parse_compose_services(cf)
        rel = str(cf.relative_to(target_dir))
        for svc in services:
            img = svc.image.lower()
            is_db = any(k in img for k in ("mysql", "mariadb", "redis"))
            if is_db:
                for port_spec, ln in svc.ports:
                    if is_public_bind(port_spec):
                        findings.append(Finding(
                            rule_id="IN-NET-001",
                            severity="HIGH",
                            title=f"Database/Redis service '{svc.name}' exposed publicly",
                            message=f"Port mapping '{port_spec}' binds backend store to 0.0.0.0.",
                            file=rel,
                            line=ln,
                            remediation="Remove public DB/Redis port mapping.",
                        ))
                continue
            if "invoiceninja" in img or "invoiceninja" in svc.name.lower():
                tag = parse_image_tag(svc.image)
                if tag in ("latest", "5", ""):
                    findings.append(Finding(
                        rule_id="IN-IMG-001",
                        severity="MEDIUM",
                        title="Unpinned Invoice Ninja image tag",
                        message=f"Image '{svc.image}' uses mutable tag '{tag or 'none'}'.",
                        file=rel,
                        line=svc.image_line,
                        remediation="Pin Invoice Ninja to a specific audited release tag.",
                        cve="CVE-2026-82030",
                    ))
                elif is_version_below(tag, (5, 14, 4)):
                    findings.append(Finding(
                        rule_id="IN-CVE-2026-153758",
                        severity="HIGH",
                        title="Invoice Ninja version within CVE-2026-82030 / CVE-2026-153758 affected window",
                        message=f"Image '{svc.image}' (tag {tag}) is <= 5.14.3; requires proxy mitigation for /api/v1/oauth_login and strict RBAC.",
                        file=rel,
                        line=svc.image_line,
                        remediation="Block /api/v1/oauth_login at reverse proxy, disable OAuth login, and upgrade once >=5.14.4 is released.",
                        cve="CVE-2026-82030",
                    ))
    return findings
