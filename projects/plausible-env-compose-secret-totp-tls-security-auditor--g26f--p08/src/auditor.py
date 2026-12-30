"""Plausible Analytics offline .env & Docker Compose security auditor."""
from __future__ import annotations
import pathlib
from typing import List, Optional
from .engine import (
    Finding,
    extract_service_env,
    is_placeholder_or_weak,
    parse_compose_services,
    parse_env_file,
    parse_exposed_ports,
    parse_semver_tuple,
    run_cli,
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
        skb = env.get("SECRET_KEY_BASE", "")
        if is_placeholder_or_weak(skb, min_len=64):
            findings.append(Finding(
                rule_id="PLAUS-001",
                severity="critical",
                title="Missing or short SECRET_KEY_BASE (< 64 bytes)",
                message="Plausible requires a 64+ byte SECRET_KEY_BASE; weak keys allow signed cursor/cookie forgery (GHSA-g297-gc38-5wjr).",
                file=file_label, service=svc, key="SECRET_KEY_BASE",
                remediation="Generate with `openssl rand -base64 48` (>= 64 chars).",
                references=[PLAUSIBLE_REFS["DOCS_CFG"], PLAUSIBLE_REFS["GHSA-g297"]],
            ))
        totp = env.get("TOTP_VAULT_KEY", "")
        if is_placeholder_or_weak(totp, min_len=32):
            findings.append(Finding(
                rule_id="PLAUS-002",
                severity="high",
                title="Missing or weak TOTP_VAULT_KEY",
                message="TOTP_VAULT_KEY encrypts 2FA TOTP secrets at rest and must be a 32-byte base64 key.",
                file=file_label, service=svc, key="TOTP_VAULT_KEY",
                remediation="Generate with `openssl rand -base64 32`.",
                references=[PLAUSIBLE_REFS["DOCS_CFG"]],
            ))
        base_url = env.get("BASE_URL", "")
        if base_url.startswith("http://") and "localhost" not in base_url and "127.0.0.1" not in base_url:
            findings.append(Finding(
                rule_id="PLAUS-003",
                severity="high",
                title="Insecure HTTP BASE_URL in production",
                message=f"BASE_URL='{base_url}' uses plaintext HTTP instead of HTTPS.",
                file=file_label, service=svc, key="BASE_URL",
                remediation="Serve Plausible behind TLS and set BASE_URL=https://...",
                references=[PLAUSIBLE_REFS["DOCS_CFG"]],
            ))
        if env.get("DISABLE_REGISTRATION", "invite_only").lower() == "false":
            findings.append(Finding(
                rule_id="PLAUS-004",
                severity="medium",
                title="Open public user registration enabled",
                message="DISABLE_REGISTRATION=false allows arbitrary internet users to register accounts.",
                file=file_label, service=svc, key="DISABLE_REGISTRATION",
                remediation="Set DISABLE_REGISTRATION=invite_only or true.",
                references=[PLAUSIBLE_REFS["DOCS_CFG"], PLAUSIBLE_REFS["CVE-2026-119564"]],
            ))

    if env_path and not compose_path:
        check_env_block(base_env, env_label)

    if compose_path:
        services = parse_compose_services(compose_path)
        for svc, cfg in services.items():
            if not isinstance(cfg, dict):
                continue
            image = str(cfg.get("image", ""))
            if "plausible" in image.lower() or svc.lower() == "plausible":
                check_env_block(extract_service_env(cfg, base_env), cmp_label, svc=svc)
                if ":" in image:
                    ver = parse_semver_tuple(image.split(":", 1)[1])
                    if ver and ver < (3, 2, 2, 0):
                        findings.append(Finding(
                            rule_id="PLAUS-005",
                            severity="critical",
                            title="Plausible image below v3.2.2 (unauthenticated RCE advisories)",
                            message=f"Image '{image}' is below v3.2.2 (affected by GHSA-mhcv-h7gf-57cf and GHSA-g297-gc38-5wjr).",
                            file=cmp_label, service=svc, key="image",
                            remediation="Upgrade Plausible image to >= v3.2.2.",
                            references=[PLAUSIBLE_REFS["GHSA-mhcv"], PLAUSIBLE_REFS["GHSA-g297"]],
                        ))
            if any(k in image.lower() or k in svc.lower() for k in ("clickhouse", "postgres")):
                for bind_ip, host_port in parse_exposed_ports(cfg):
                    if bind_ip in ("0.0.0.0", "::", ""):
                        findings.append(Finding(
                            rule_id="PLAUS-006",
                            severity="high",
                            title="ClickHouse/Postgres port exposed on 0.0.0.0",
                            message=f"Service '{svc}' exposes port {host_port} on {bind_ip}.",
                            file=cmp_label, service=svc, key="ports",
                            remediation="Keep ClickHouse and PostgreSQL internal to the Docker network.",
                            references=[PLAUSIBLE_REFS["DOCS_CFG"]],
                        ))
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("plausible-security-auditor", audit_plausible))
