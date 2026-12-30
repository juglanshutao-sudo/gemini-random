"""Plausible Analytics offline .env & Docker Compose security auditor (V2 hardened)."""
from __future__ import annotations
import pathlib
from typing import List, Optional
from urllib.parse import urlparse
from .engine import (
    Finding, audit_container_escape, extract_image_tag, extract_service_env,
    is_placeholder_or_weak, is_wildcard_bind, parse_compose_services,
    parse_env_file, parse_exposed_ports, parse_semver_tuple, run_cli,
)

PLAUSIBLE_REFS = {
    "GHSA-mhcv": "https://github.com/plausible/analytics/security/advisories/GHSA-mhcv-h7gf-57cf",
    "GHSA-g297": "https://github.com/plausible/analytics/security/advisories/GHSA-g297-gc38-5wjr",
    "CVE-2026-119564": "https://nvd.nist.gov/vuln/detail/CVE-2026-119564",
    "DOCS_CFG": "https://github.com/plausible/community-edition/wiki/Configuration",
}


def audit_plausible(env_path: Optional[pathlib.Path], compose_path: Optional[pathlib.Path]) -> List[Finding]:
    findings: List[Finding] = []
    base_env = parse_env_file(env_path) if env_path else {}
    env_label = str(env_path) if env_path else ".env"
    cmp_label = str(compose_path) if compose_path else "docker-compose.yml"

    def check_env_block(env: dict, file_label: str, svc: str = "") -> None:
        if is_placeholder_or_weak(env.get("SECRET_KEY_BASE", ""), min_len=64):
            findings.append(Finding(
                rule_id="PLAUS-001", severity="critical", title="Missing or short SECRET_KEY_BASE (< 64 bytes)",
                message="Plausible requires a 64+ byte SECRET_KEY_BASE (see GHSA-g297-gc38-5wjr).",
                file=file_label, service=svc, key="SECRET_KEY_BASE",
                remediation="Generate with `openssl rand -base64 48`.", references=[PLAUSIBLE_REFS["DOCS_CFG"], PLAUSIBLE_REFS["GHSA-g297"]],
            ))
        if is_placeholder_or_weak(env.get("TOTP_VAULT_KEY", ""), min_len=43):
            findings.append(Finding(
                rule_id="PLAUS-002", severity="high", title="Missing or weak TOTP_VAULT_KEY (< 32-byte base64)",
                message="TOTP_VAULT_KEY must be a 32-byte base64 key (44 chars).",
                file=file_label, service=svc, key="TOTP_VAULT_KEY",
                remediation="Generate with `openssl rand -base64 32`.", references=[PLAUSIBLE_REFS["DOCS_CFG"]],
            ))
        raw_url = env.get("BASE_URL", "").strip()
        if raw_url:
            parsed = urlparse(raw_url)
            host = (parsed.hostname or "").lower()
            if parsed.scheme.lower() == "http" and host not in ("localhost", "127.0.0.1", "::1"):
                findings.append(Finding(
                    rule_id="PLAUS-003", severity="high", title="Insecure HTTP BASE_URL in production",
                    message=f"BASE_URL uses plaintext http:// for host '{host}' (credentials redacted).",
                    file=file_label, service=svc, key="BASE_URL",
                    remediation="Serve Plausible behind TLS and set BASE_URL=https://...", references=[PLAUSIBLE_REFS["DOCS_CFG"]],
                ))
        if env.get("DISABLE_REGISTRATION", "invite_only").lower() == "false":
            findings.append(Finding(
                rule_id="PLAUS-004", severity="medium", title="Open public registration enabled",
                message="DISABLE_REGISTRATION=false allows arbitrary public sign-ups.",
                file=file_label, service=svc, key="DISABLE_REGISTRATION",
                remediation="Set DISABLE_REGISTRATION=invite_only or true.",
                references=[PLAUSIBLE_REFS["DOCS_CFG"], PLAUSIBLE_REFS["CVE-2026-119564"]],
            ))

    checked_env = False
    if compose_path:
        for svc, cfg in parse_compose_services(compose_path).items():
            if not isinstance(cfg, dict):
                continue
            findings.extend(audit_container_escape(svc, cfg, cmp_label, "PLAUS", PLAUSIBLE_REFS["DOCS_CFG"]))
            image = str(cfg.get("image", ""))
            if "plausible" in image.lower() or svc.lower() == "plausible":
                check_env_block(extract_service_env(cfg, base_env, compose_path), cmp_label, svc=svc)
                checked_env = True
                tag = extract_image_tag(image)
                if not tag or tag.lower() == "latest":
                    findings.append(Finding(
                        rule_id="PLAUS-007", severity="high", title="Unpinned Plausible image tag",
                        message=f"Service '{svc}' uses unpinned image '{image}'.",
                        file=cmp_label, service=svc, key="image",
                        remediation="Pin Plausible image to >= v3.2.2.", references=[PLAUSIBLE_REFS["GHSA-g297"]],
                    ))
                else:
                    ver = parse_semver_tuple(tag)
                    if ver and ver < (3, 2, 2, 3, 0):
                        findings.append(Finding(
                            rule_id="PLAUS-005", severity="critical", title="Plausible image below v3.2.2 (RCE advisories)",
                            message=f"Image '{image}' is below v3.2.2 (GHSA-mhcv-h7gf-57cf / GHSA-g297-gc38-5wjr).",
                            file=cmp_label, service=svc, key="image",
                            remediation="Upgrade Plausible image to >= v3.2.2.",
                            references=[PLAUSIBLE_REFS["GHSA-mhcv"], PLAUSIBLE_REFS["GHSA-g297"]],
                        ))
            if any(k in image.lower() or k in svc.lower() for k in ("clickhouse", "postgres")):
                for bind_ip, host_port in parse_exposed_ports(cfg):
                    if is_wildcard_bind(bind_ip):
                        findings.append(Finding(
                            rule_id="PLAUS-006", severity="high", title="ClickHouse/Postgres exposed on wildcard interface",
                            message=f"Service '{svc}' exposes port {host_port} on {bind_ip}.",
                            file=cmp_label, service=svc, key="ports",
                            remediation="Bind strictly to 127.0.0.1 / [::1] or keep internal.", references=[PLAUSIBLE_REFS["DOCS_CFG"]],
                        ))
    if env_path and not checked_env:
        check_env_block(base_env, env_label)
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("plausible-security-auditor", audit_plausible))
