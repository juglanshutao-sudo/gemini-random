"""Plane (makeplane/plane) offline .env & Docker Compose security auditor."""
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
                rule_id="PLANE-001",
                severity="critical",
                title="Missing or weak Django SECRET_KEY",
                message="SECRET_KEY signs sessions and CSRF/invite tokens; weak keys allow session forgery.",
                file=file_label, service=svc, key="SECRET_KEY",
                remediation="Set SECRET_KEY to a unique 50+ character random string.",
                references=[PLANE_REFS["DOCS_ENV"]],
            ))
        if env.get("DEBUG", "0").lower() in ("1", "true", "yes"):
            findings.append(Finding(
                rule_id="PLANE-002",
                severity="high",
                title="DEBUG mode enabled in Plane API",
                message="DEBUG=1 exposes internal Django tracebacks and environment secrets.",
                file=file_label, service=svc, key="DEBUG",
                remediation="Set DEBUG=0 in production.",
                references=[PLANE_REFS["DOCS_ENV"]],
            ))
        cors = env.get("CORS_ALLOWED_ORIGINS", "")
        if "*" in cors:
            findings.append(Finding(
                rule_id="PLANE-003",
                severity="high",
                title="Wildcard CORS_ALLOWED_ORIGINS configured",
                message="CORS_ALLOWED_ORIGINS contains '*', permitting cross-origin credentialed requests.",
                file=file_label, service=svc, key="CORS_ALLOWED_ORIGINS",
                remediation="Restrict CORS_ALLOWED_ORIGINS to your exact Plane HTTPS origin(s).",
                references=[PLANE_REFS["DOCS_ENV"]],
            ))
        if env.get("SSL_VERIFY", "1").lower() in ("0", "false", "no"):
            findings.append(Finding(
                rule_id="PLANE-004",
                severity="high",
                title="TLS certificate verification disabled (SSL_VERIFY=0)",
                message="Disabling SSL_VERIFY exposes OAuth/webhook/S3 calls to MITM interception.",
                file=file_label, service=svc, key="SSL_VERIFY",
                remediation="Set SSL_VERIFY=1 and install your internal CA bundle if needed.",
                references=[PLANE_REFS["DOCS_ENV"]],
            ))
        if env.get("TRUSTED_PROXIES", "").strip() == "*":
            findings.append(Finding(
                rule_id="PLANE-005",
                severity="medium",
                title="Wildcard TRUSTED_PROXIES allows X-Forwarded-For spoofing",
                message="TRUSTED_PROXIES=* lets arbitrary clients spoof client IP headers.",
                file=file_label, service=svc, key="TRUSTED_PROXIES",
                remediation="Restrict TRUSTED_PROXIES to your reverse proxy subnet/IP.",
                references=[PLANE_REFS["DOCS_ENV"]],
            ))
        for sk in ("POSTGRES_PASSWORD", "AWS_SECRET_ACCESS_KEY", "RABBITMQ_DEFAULT_PASS"):
            if sk in env and is_placeholder_or_weak(env[sk], min_len=16):
                findings.append(Finding(
                    rule_id="PLANE-006",
                    severity="high",
                    title=f"Weak credential for {sk}",
                    message=f"{sk} is weak or uses a default placeholder.",
                    file=file_label, service=svc, key=sk,
                    remediation=f"Rotate {sk} to a 24+ char random secret.",
                    references=[PLANE_REFS["DOCS_ENV"]],
                ))

    if env_path and not compose_path:
        check_env_block(base_env, env_label)

    if compose_path:
        services = parse_compose_services(compose_path)
        for svc, cfg in services.items():
            if not isinstance(cfg, dict):
                continue
            image = str(cfg.get("image", ""))
            if "plane" in image.lower() or svc.lower() in ("api", "worker", "beat-worker", "plane-api"):
                svc_env = extract_service_env(cfg, base_env)
                if "api" in svc.lower() or "backend" in image.lower():
                    check_env_block(svc_env, cmp_label, svc=svc)
                if "plane" in image.lower() and ":" in image:
                    ver = parse_semver_tuple(image.split(":", 1)[1])
                    if ver and ver < (1, 5, 2, 0):
                        findings.append(Finding(
                            rule_id="PLANE-007",
                            severity="critical",
                            title="Plane image below 1.5.2 (known SSRF / invite-token exposure)",
                            message=f"Image '{image}' is older than 1.5.2 (affected by CVE-2024-31461 / CVE-2026-155669 / CVE-2026-111869).",
                            file=cmp_label, service=svc, key="image",
                            remediation="Upgrade Plane images to >= v1.5.2.",
                            references=[PLANE_REFS["CVE-2024-31461"], PLANE_REFS["CVE-2026-155669"], PLANE_REFS["CVE-2026-111869"]],
                        ))
            if any(k in image.lower() or k in svc.lower() for k in ("postgres", "redis", "rabbitmq", "minio")):
                for bind_ip, host_port in parse_exposed_ports(cfg):
                    if bind_ip in ("0.0.0.0", "::", ""):
                        findings.append(Finding(
                            rule_id="PLANE-008",
                            severity="high",
                            title="Internal datastore port exposed on 0.0.0.0",
                            message=f"Service '{svc}' exposes port {host_port} on {bind_ip}.",
                            file=cmp_label, service=svc, key="ports",
                            remediation="Keep internal Plane datastores on the private Docker network or 127.0.0.1.",
                            references=[PLANE_REFS["DOCS_COMPOSE"]],
                        ))
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("plane-security-auditor", audit_plane))
