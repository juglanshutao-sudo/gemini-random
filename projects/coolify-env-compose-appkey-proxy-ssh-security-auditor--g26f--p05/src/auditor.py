"""Coolify offline .env & Docker Compose security auditor."""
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

COOLIFY_REFS = {
    "CVE-2025-22605": "https://nvd.nist.gov/vuln/detail/CVE-2025-22605",
    "CVE-2026-34594": "https://nvd.nist.gov/vuln/detail/CVE-2026-34594",
    "CVE-2026-59734": "https://nvd.nist.gov/vuln/detail/CVE-2026-59734",
    "DOCS_SEC": "https://coolify.io/docs/core/security-model",
    "DOCS_NET": "https://coolify.io/docs/core/networking-in-coolify",
    "DOCS_SSH": "https://coolify.io/docs/core/infrastructure/servers/security",
}


def audit_coolify(env_path: Optional[pathlib.Path], compose_path: Optional[pathlib.Path]) -> List[Finding]:
    findings: List[Finding] = []
    base_env = parse_env_file(env_path) if env_path else {}
    env_label = str(env_path) if env_path else ".env"
    cmp_label = str(compose_path) if compose_path else "docker-compose.yml"

    def check_env_block(env: dict, file_label: str, svc: str = "") -> None:
        app_key = env.get("APP_KEY", "")
        if not app_key or is_placeholder_or_weak(app_key.replace("base64:", ""), min_len=32):
            findings.append(Finding(
                rule_id="COOLIFY-001",
                severity="critical",
                title="Missing or weak APP_KEY",
                message="APP_KEY encrypts SSH private keys and secrets in Coolify's database; it must be a 32-byte base64 key.",
                file=file_label, service=svc, key="APP_KEY",
                remediation="Generate a strong 32-byte random APP_KEY (base64:...) and back it up separately from the DB.",
                references=[COOLIFY_REFS["DOCS_SEC"]],
            ))
        if env.get("APP_DEBUG", "false").lower() in ("true", "1", "yes"):
            findings.append(Finding(
                rule_id="COOLIFY-002",
                severity="high",
                title="APP_DEBUG enabled in production",
                message="APP_DEBUG=true exposes stack traces and environment variables on unhandled errors.",
                file=file_label, service=svc, key="APP_DEBUG",
                remediation="Set APP_DEBUG=false in production.",
                references=[COOLIFY_REFS["DOCS_SEC"]],
            ))
        for sec_key in ("DB_PASSWORD", "REDIS_PASSWORD", "PUSHER_APP_SECRET"):
            if sec_key in env and is_placeholder_or_weak(env[sec_key], min_len=16):
                findings.append(Finding(
                    rule_id="COOLIFY-003",
                    severity="high",
                    title=f"Weak or placeholder {sec_key}",
                    message=f"{sec_key} uses a weak or placeholder value.",
                    file=file_label, service=svc, key=sec_key,
                    remediation=f"Replace {sec_key} with at least 24 bytes of cryptographically random entropy.",
                    references=[COOLIFY_REFS["DOCS_SEC"]],
                ))

    if env_path and not compose_path:
        check_env_block(base_env, env_label)

    if compose_path:
        services = parse_compose_services(compose_path)
        for svc, cfg in services.items():
            if not isinstance(cfg, dict):
                continue
            image = str(cfg.get("image", ""))
            is_coolify = "coolify" in image.lower() or "coolify" in svc.lower()
            is_db = any(k in image.lower() or k in svc.lower() for k in ("postgres", "redis", "soketi"))
            if is_coolify:
                svc_env = extract_service_env(cfg, base_env)
                check_env_block(svc_env, cmp_label, svc=svc)
                # Image version check against CVE-2026-34594 (< 4.0.0-beta.471)
                if ":" not in image or image.endswith(":latest"):
                    findings.append(Finding(
                        rule_id="COOLIFY-004",
                        severity="high",
                        title="Unpinned Coolify image tag (:latest)",
                        message=f"Service '{svc}' uses unpinned image '{image}'; pin >= 4.0.0-beta.471 to prevent regressions.",
                        file=cmp_label, service=svc, key="image",
                        remediation="Pin Coolify image to >= 4.0.0-beta.471 (fixes CVE-2025-22605, CVE-2026-34594, CVE-2026-59734).",
                        references=[COOLIFY_REFS["CVE-2026-34594"], COOLIFY_REFS["CVE-2026-59734"]],
                    ))
                else:
                    ver = parse_semver_tuple(image.split(":", 1)[1])
                    if ver and ver < (4, 0, 0, 471):
                        findings.append(Finding(
                            rule_id="COOLIFY-005",
                            severity="critical",
                            title="Coolify version vulnerable to authenticated RCE",
                            message=f"Image '{image}' is below 4.0.0-beta.471 (affected by CVE-2025-22605 / CVE-2026-34594 / CVE-2026-59734).",
                            file=cmp_label, service=svc, key="image",
                            remediation="Upgrade Coolify image to 4.0.0-beta.471 or newer.",
                            references=[COOLIFY_REFS["CVE-2025-22605"], COOLIFY_REFS["CVE-2026-34594"], COOLIFY_REFS["CVE-2026-59734"]],
                        ))

            # Privileged / Docker socket check
            if cfg.get("privileged") is True:
                findings.append(Finding(
                    rule_id="COOLIFY-006",
                    severity="critical",
                    title="Privileged container enabled",
                    message=f"Service '{svc}' runs with privileged: true, enabling full host escape.",
                    file=cmp_label, service=svc, key="privileged",
                    remediation="Remove privileged: true and grant only minimal Linux capabilities.",
                    references=[COOLIFY_REFS["DOCS_SEC"]],
                ))
            for vol in cfg.get("volumes") or []:
                vs = str(vol)
                if "docker.sock" in vs and ":ro" not in vs:
                    findings.append(Finding(
                        rule_id="COOLIFY-007",
                        severity="high",
                        title="Writable Docker socket mounted into container",
                        message=f"Service '{svc}' mounts /var/run/docker.sock read-write; any RCE yields host root.",
                        file=cmp_label, service=svc, key="volumes",
                        remediation="Isolate Coolify control plane or mediate Docker API access via a read-only/restricted socket proxy.",
                        references=[COOLIFY_REFS["DOCS_SEC"], COOLIFY_REFS["CVE-2026-34594"]],
                    ))
            # Direct host port exposure bypassing coolify-proxy on DB/Redis
            if is_db:
                for bind_ip, host_port in parse_exposed_ports(cfg):
                    if bind_ip in ("0.0.0.0", "::", ""):
                        findings.append(Finding(
                            rule_id="COOLIFY-008",
                            severity="high",
                            title="Database/cache service exposed on 0.0.0.0",
                            message=f"Service '{svc}' publishes port {host_port} on {bind_ip}, bypassing coolify-proxy.",
                            file=cmp_label, service=svc, key="ports",
                            remediation="Remove host port publishing or bind strictly to 127.0.0.1.",
                            references=[COOLIFY_REFS["DOCS_NET"]],
                        ))
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("coolify-security-auditor", audit_coolify))
