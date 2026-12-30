"""Budibase offline .env & Docker Compose security auditor."""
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

BUDIBASE_REFS = {
    "CVE-2026-31818": "https://nvd.nist.gov/vuln/detail/CVE-2026-31818",
    "CVE-2026-35216": "https://nvd.nist.gov/vuln/detail/CVE-2026-35216",
    "GHSA-pqcr": "https://github.com/Budibase/budibase/security/advisories/GHSA-pqcr-jmfv-c9cp",
    "DOCS_SETTINGS": "https://docs.budibase.com/docs/hosting-settings",
    "DOCS_DOCKER": "https://docs.budibase.com/docs/docker",
}


def audit_budibase(env_path: Optional[pathlib.Path], compose_path: Optional[pathlib.Path]) -> List[Finding]:
    findings: List[Finding] = []
    base_env = parse_env_file(env_path) if env_path else {}
    env_label = str(env_path) if env_path else ".env"
    cmp_label = str(compose_path) if compose_path else "docker-compose.yml"

    def check_env_block(env: dict, file_label: str, svc: str = "") -> None:
        for key, rid in [
            ("JWT_SECRET", "BUDI-001"),
            ("INTERNAL_API_KEY", "BUDI-002"),
            ("API_ENCRYPTION_KEY", "BUDI-003"),
        ]:
            if is_placeholder_or_weak(env.get(key, ""), min_len=24):
                findings.append(Finding(
                    rule_id=rid,
                    severity="critical",
                    title=f"Missing or weak {key}",
                    message=f"{key} protects Budibase auth tokens or inter-service APIs and must be >= 24 random chars.",
                    file=file_label, service=svc, key=key,
                    remediation=f"Generate a 32+ byte random {key} before first boot.",
                    references=[BUDIBASE_REFS["DOCS_DOCKER"], BUDIBASE_REFS["DOCS_SETTINGS"]],
                ))
        if env.get("OIDC_ALLOW_UNVERIFIED_EMAIL_LINKING", "false").lower() in ("true", "1", "yes"):
            findings.append(Finding(
                rule_id="BUDI-004",
                severity="high",
                title="Unverified OIDC email linking enabled",
                message="OIDC_ALLOW_UNVERIFIED_EMAIL_LINKING=true permits account takeover via unverified IdP emails.",
                file=file_label, service=svc, key="OIDC_ALLOW_UNVERIFIED_EMAIL_LINKING",
                remediation="Set OIDC_ALLOW_UNVERIFIED_EMAIL_LINKING=false.",
                references=[BUDIBASE_REFS["DOCS_SETTINGS"]],
            ))
        bl = env.get("BLACKLIST_IPS", "").strip()
        if not bl or "169.254.169.254" not in bl:
            findings.append(Finding(
                rule_id="BUDI-005",
                severity="high",
                title="SSRF metadata IP missing from BLACKLIST_IPS",
                message="BLACKLIST_IPS does not block cloud metadata endpoint 169.254.169.254 (see CVE-2026-31818).",
                file=file_label, service=svc, key="BLACKLIST_IPS",
                remediation="Configure BLACKLIST_IPS to include 169.254.169.254, 127.0.0.0/8, and RFC1918 ranges plus egress firewalling.",
                references=[BUDIBASE_REFS["CVE-2026-31818"], BUDIBASE_REFS["DOCS_SETTINGS"]],
            ))
        for sk in ("REDIS_PASSWORD", "COUCHDB_PASSWORD"):
            if sk in env and is_placeholder_or_weak(env[sk], min_len=16):
                findings.append(Finding(
                    rule_id="BUDI-006",
                    severity="high",
                    title=f"Weak datastore password {sk}",
                    message=f"{sk} uses a weak or default value.",
                    file=file_label, service=svc, key=sk,
                    remediation=f"Set a strong random {sk}.",
                    references=[BUDIBASE_REFS["DOCS_DOCKER"]],
                ))

    if env_path and not compose_path:
        check_env_block(base_env, env_label)

    if compose_path:
        services = parse_compose_services(compose_path)
        for svc, cfg in services.items():
            if not isinstance(cfg, dict):
                continue
            image = str(cfg.get("image", ""))
            if "budibase" in image.lower() or "app-service" in svc.lower() or "worker-service" in svc.lower():
                if "app" in svc.lower() or "budibase/budibase" in image.lower():
                    check_env_block(extract_service_env(cfg, base_env), cmp_label, svc=svc)
                if "budibase" in image.lower() and ":" in image:
                    ver = parse_semver_tuple(image.split(":", 1)[1])
                    if ver and ver < (3, 33, 4, 0):
                        findings.append(Finding(
                            rule_id="BUDI-007",
                            severity="critical",
                            title="Budibase image below 3.33.4 (RCE / SSRF)",
                            message=f"Image '{image}' is below 3.33.4 (affected by CVE-2026-35216, CVE-2026-31818, GHSA-pqcr-jmfv-c9cp).",
                            file=cmp_label, service=svc, key="image",
                            remediation="Upgrade Budibase images to >= 3.33.4.",
                            references=[BUDIBASE_REFS["CVE-2026-35216"], BUDIBASE_REFS["CVE-2026-31818"], BUDIBASE_REFS["GHSA-pqcr"]],
                        ))
            if any(k in image.lower() or k in svc.lower() for k in ("couchdb", "redis", "minio")):
                for bind_ip, host_port in parse_exposed_ports(cfg):
                    if bind_ip in ("0.0.0.0", "::", ""):
                        findings.append(Finding(
                            rule_id="BUDI-008",
                            severity="high",
                            title="Internal CouchDB/Redis/MinIO port exposed on 0.0.0.0",
                            message=f"Service '{svc}' publishes port {host_port} on {bind_ip}.",
                            file=cmp_label, service=svc, key="ports",
                            remediation="Remove public port mapping or bind to 127.0.0.1.",
                            references=[BUDIBASE_REFS["DOCS_DOCKER"]],
                        ))
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("budibase-security-auditor", audit_budibase))
