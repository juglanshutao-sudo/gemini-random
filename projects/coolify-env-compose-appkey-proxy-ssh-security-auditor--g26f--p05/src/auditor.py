"""Coolify offline .env & Docker Compose security auditor (V2 hardened)."""
from __future__ import annotations
import pathlib
from typing import List, Optional
from .engine import (
    Finding, audit_container_escape, extract_image_tag, extract_service_env,
    is_placeholder_or_weak, is_wildcard_bind, parse_compose_services,
    parse_env_file, parse_exposed_ports, parse_semver_tuple, run_cli,
)

COOLIFY_REFS = {
    "CVE-2025-22605": "https://nvd.nist.gov/vuln/detail/CVE-2025-22605",
    "CVE-2026-34594": "https://nvd.nist.gov/vuln/detail/CVE-2026-34594",
    "CVE-2026-59734": "https://nvd.nist.gov/vuln/detail/CVE-2026-59734",
    "DOCS_SEC": "https://coolify.io/docs/core/security-model",
    "DOCS_NET": "https://coolify.io/docs/core/networking-in-coolify",
}


def audit_coolify(env_path: Optional[pathlib.Path], compose_path: Optional[pathlib.Path]) -> List[Finding]:
    findings: List[Finding] = []
    base_env = parse_env_file(env_path) if env_path else {}
    env_label = str(env_path) if env_path else ".env"
    cmp_label = str(compose_path) if compose_path else "docker-compose.yml"

    def check_env_block(env: dict, file_label: str, svc: str = "") -> None:
        app_key = env.get("APP_KEY", "")
        raw_k = app_key.removeprefix("base64:")
        min_k = 43 if app_key.startswith("base64:") else 32
        if not app_key or is_placeholder_or_weak(raw_k, min_len=min_k):
            findings.append(Finding(
                rule_id="COOLIFY-001", severity="critical", title="Missing or weak APP_KEY",
                message="APP_KEY encrypts SSH private keys and DB secrets; provide a 32-byte base64 key (44 chars).",
                file=file_label, service=svc, key="APP_KEY",
                remediation="Generate a 32-byte random APP_KEY (base64:...) and store an offline backup.",
                references=[COOLIFY_REFS["DOCS_SEC"]],
            ))
        if env.get("APP_DEBUG", "false").lower() in ("true", "1", "yes"):
            findings.append(Finding(
                rule_id="COOLIFY-002", severity="high", title="APP_DEBUG enabled in production",
                message="APP_DEBUG=true exposes stack traces and runtime secrets.",
                file=file_label, service=svc, key="APP_DEBUG",
                remediation="Set APP_DEBUG=false.", references=[COOLIFY_REFS["DOCS_SEC"]],
            ))
        for sk in ("DB_PASSWORD", "REDIS_PASSWORD", "PUSHER_APP_SECRET"):
            if sk in env and is_placeholder_or_weak(env[sk], min_len=16):
                findings.append(Finding(
                    rule_id="COOLIFY-003", severity="high", title=f"Weak or placeholder {sk}",
                    message=f"{sk} uses a weak or placeholder secret.",
                    file=file_label, service=svc, key=sk,
                    remediation=f"Rotate {sk} to >= 24 random characters.", references=[COOLIFY_REFS["DOCS_SEC"]],
                ))

    checked_env = False
    if compose_path:
        for svc, cfg in parse_compose_services(compose_path).items():
            if not isinstance(cfg, dict):
                continue
            findings.extend(audit_container_escape(svc, cfg, cmp_label, "COOLIFY", COOLIFY_REFS["DOCS_SEC"]))
            image = str(cfg.get("image", ""))
            is_coolify = "coolify" in image.lower() or "coolify" in svc.lower()
            is_db = any(k in image.lower() or k in svc.lower() for k in ("postgres", "redis", "soketi"))
            if is_coolify:
                check_env_block(extract_service_env(cfg, base_env, compose_path), cmp_label, svc=svc)
                checked_env = True
                tag = extract_image_tag(image)
                if not tag or tag.lower() == "latest":
                    findings.append(Finding(
                        rule_id="COOLIFY-004", severity="high", title="Unpinned Coolify image tag",
                        message=f"Service '{svc}' uses unpinned image '{image}'.",
                        file=cmp_label, service=svc, key="image",
                        remediation="Pin image to >= 4.0.0-beta.471.",
                        references=[COOLIFY_REFS["CVE-2026-34594"]],
                    ))
                else:
                    ver = parse_semver_tuple(tag)
                    if ver and ver < (4, 0, 0, 1, 471):
                        findings.append(Finding(
                            rule_id="COOLIFY-005", severity="critical", title="Coolify version vulnerable to authenticated RCE",
                            message=f"Image '{image}' is below 4.0.0-beta.471 (CVE-2025-22605 / CVE-2026-34594 / CVE-2026-59734).",
                            file=cmp_label, service=svc, key="image",
                            remediation="Upgrade Coolify image to >= 4.0.0-beta.471.",
                            references=[COOLIFY_REFS["CVE-2025-22605"], COOLIFY_REFS["CVE-2026-34594"], COOLIFY_REFS["CVE-2026-59734"]],
                        ))
            if is_db:
                for bind_ip, host_port in parse_exposed_ports(cfg):
                    if is_wildcard_bind(bind_ip):
                        findings.append(Finding(
                            rule_id="COOLIFY-008", severity="high", title="Database/cache exposed on wildcard interface",
                            message=f"Service '{svc}' publishes port {host_port} on {bind_ip}.",
                            file=cmp_label, service=svc, key="ports",
                            remediation="Bind strictly to 127.0.0.1 / [::1] or remove host port mapping.",
                            references=[COOLIFY_REFS["DOCS_NET"]],
                        ))
    if env_path and not checked_env:
        check_env_block(base_env, env_label)
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("coolify-security-auditor", audit_coolify))
