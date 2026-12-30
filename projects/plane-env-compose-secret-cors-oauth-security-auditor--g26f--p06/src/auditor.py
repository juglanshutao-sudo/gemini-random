"""Plane offline .env & Docker Compose security auditor (V2 hardened)."""
from __future__ import annotations
import pathlib
from typing import List, Optional
from .engine import (
    Finding, audit_container_escape, extract_image_tag, extract_service_env,
    is_placeholder_or_weak, is_wildcard_bind, parse_compose_services,
    parse_env_file, parse_exposed_ports, parse_semver_tuple, run_cli,
)

PLANE_REFS = {
    "CVE-2024-31461": "https://nvd.nist.gov/vuln/detail/CVE-2024-31461",
    "CVE-2026-155669": "https://nvd.nist.gov/vuln/detail/CVE-2026-155669",
    "CVE-2026-111869": "https://nvd.nist.gov/vuln/detail/CVE-2026-111869",
    "DOCS_ENV": "https://developers.plane.so/self-hosting/govern/environment-variables",
    "DOCS_COMPOSE": "https://developers.plane.so/self-hosting/methods/docker-compose",
}


def audit_plane(env_path: Optional[pathlib.Path], compose_path: Optional[pathlib.Path]) -> List[Finding]:
    findings: List[Finding] = []
    base_env = parse_env_file(env_path) if env_path else {}
    env_label = str(env_path) if env_path else ".env"
    cmp_label = str(compose_path) if compose_path else "docker-compose.yml"

    def check_env_block(env: dict, file_label: str, svc: str = "") -> None:
        if is_placeholder_or_weak(env.get("SECRET_KEY", ""), min_len=32):
            findings.append(Finding(
                rule_id="PLANE-001", severity="critical", title="Missing or weak Django SECRET_KEY",
                message="SECRET_KEY signs sessions and invite tokens.",
                file=file_label, service=svc, key="SECRET_KEY",
                remediation="Set SECRET_KEY to a unique 50+ char random string.", references=[PLANE_REFS["DOCS_ENV"]],
            ))
        if env.get("DEBUG", "0").lower() in ("1", "true", "yes"):
            findings.append(Finding(
                rule_id="PLANE-002", severity="high", title="DEBUG mode enabled",
                message="DEBUG=1 exposes Django tracebacks and environment variables.",
                file=file_label, service=svc, key="DEBUG",
                remediation="Set DEBUG=0.", references=[PLANE_REFS["DOCS_ENV"]],
            ))
        if "*" in env.get("CORS_ALLOWED_ORIGINS", ""):
            findings.append(Finding(
                rule_id="PLANE-003", severity="high", title="Wildcard CORS_ALLOWED_ORIGINS",
                message="Wildcard CORS allows untrusted cross-origin requests.",
                file=file_label, service=svc, key="CORS_ALLOWED_ORIGINS",
                remediation="Restrict CORS_ALLOWED_ORIGINS to exact HTTPS origin(s).", references=[PLANE_REFS["DOCS_ENV"]],
            ))
        if env.get("SSL_VERIFY", "1").lower() in ("0", "false", "no"):
            findings.append(Finding(
                rule_id="PLANE-004", severity="high", title="TLS verification disabled (SSL_VERIFY=0)",
                message="Disabling SSL_VERIFY exposes outbound OAuth/webhook/S3 calls to MITM.",
                file=file_label, service=svc, key="SSL_VERIFY",
                remediation="Set SSL_VERIFY=1.", references=[PLANE_REFS["DOCS_ENV"]],
            ))
        tp = {t.strip() for t in env.get("TRUSTED_PROXIES", "").split(",") if t.strip()}
        if tp & {"*", "0.0.0.0/0", "::/0"}:
            findings.append(Finding(
                rule_id="PLANE-005", severity="medium", title="Overly permissive TRUSTED_PROXIES",
                message="Wildcard or /0 TRUSTED_PROXIES enables X-Forwarded-For spoofing.",
                file=file_label, service=svc, key="TRUSTED_PROXIES",
                remediation="Restrict TRUSTED_PROXIES to your reverse proxy IP/subnet.", references=[PLANE_REFS["DOCS_ENV"]],
            ))
        for sk in ("POSTGRES_PASSWORD", "AWS_SECRET_ACCESS_KEY", "RABBITMQ_DEFAULT_PASS"):
            if sk in env and is_placeholder_or_weak(env[sk], min_len=16):
                findings.append(Finding(
                    rule_id="PLANE-006", severity="high", title=f"Weak credential {sk}",
                    message=f"{sk} is weak or placeholder.",
                    file=file_label, service=svc, key=sk,
                    remediation=f"Rotate {sk} to >= 24 random chars.", references=[PLANE_REFS["DOCS_ENV"]],
                ))

    checked_env = False
    if compose_path:
        for svc, cfg in parse_compose_services(compose_path).items():
            if not isinstance(cfg, dict):
                continue
            findings.extend(audit_container_escape(svc, cfg, cmp_label, "PLANE", PLANE_REFS["DOCS_COMPOSE"]))
            image = str(cfg.get("image", ""))
            if "plane" in image.lower() or svc.lower() in ("api", "worker", "beat-worker", "plane-api"):
                if "api" in svc.lower() or "backend" in image.lower() or not checked_env:
                    check_env_block(extract_service_env(cfg, base_env, compose_path), cmp_label, svc=svc)
                    checked_env = True
                if "plane" in image.lower():
                    tag = extract_image_tag(image)
                    if not tag or tag.lower() == "latest":
                        findings.append(Finding(
                            rule_id="PLANE-009", severity="high", title="Unpinned Plane image tag",
                            message=f"Service '{svc}' uses unpinned image '{image}'.",
                            file=cmp_label, service=svc, key="image",
                            remediation="Pin Plane image to >= v1.5.2.", references=[PLANE_REFS["CVE-2026-155669"]],
                        ))
                    else:
                        ver = parse_semver_tuple(tag)
                        if ver and ver < (1, 5, 2, 3, 0):
                            findings.append(Finding(
                                rule_id="PLANE-007", severity="critical", title="Plane image below v1.5.2",
                                message=f"Image '{image}' is below 1.5.2 (CVE-2024-31461 / CVE-2026-155669 / CVE-2026-111869).",
                                file=cmp_label, service=svc, key="image",
                                remediation="Upgrade Plane images to >= v1.5.2.",
                                references=[PLANE_REFS["CVE-2024-31461"], PLANE_REFS["CVE-2026-155669"]],
                            ))
            if any(k in image.lower() or k in svc.lower() for k in ("postgres", "redis", "rabbitmq", "minio")):
                for bind_ip, host_port in parse_exposed_ports(cfg):
                    if is_wildcard_bind(bind_ip):
                        findings.append(Finding(
                            rule_id="PLANE-008", severity="high", title="Internal datastore exposed on wildcard interface",
                            message=f"Service '{svc}' exposes port {host_port} on {bind_ip}.",
                            file=cmp_label, service=svc, key="ports",
                            remediation="Bind strictly to 127.0.0.1 / [::1] or keep internal.", references=[PLANE_REFS["DOCS_COMPOSE"]],
                        ))
    if env_path and not checked_env:
        check_env_block(base_env, env_label)
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("plane-security-auditor", audit_plane))
