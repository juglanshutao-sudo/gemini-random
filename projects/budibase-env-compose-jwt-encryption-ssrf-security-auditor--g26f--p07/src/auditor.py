"""Budibase offline .env & Docker Compose security auditor (V2 hardened)."""
from __future__ import annotations
import pathlib
from typing import List, Optional
from .engine import (
    Finding, audit_container_escape, extract_image_tag, extract_service_env,
    is_placeholder_or_weak, is_wildcard_bind, parse_compose_services,
    parse_env_file, parse_exposed_ports, parse_semver_tuple, run_cli,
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
        for key, rid in [("JWT_SECRET", "BUDI-001"), ("INTERNAL_API_KEY", "BUDI-002"), ("API_ENCRYPTION_KEY", "BUDI-003")]:
            if is_placeholder_or_weak(env.get(key, ""), min_len=24):
                findings.append(Finding(
                    rule_id=rid, severity="critical", title=f"Missing or weak {key}",
                    message=f"{key} must be >= 24 high-entropy chars.",
                    file=file_label, service=svc, key=key,
                    remediation=f"Generate a 32-byte random {key}.", references=[BUDIBASE_REFS["DOCS_DOCKER"]],
                ))
        if env.get("OIDC_ALLOW_UNVERIFIED_EMAIL_LINKING", "false").lower() in ("true", "1", "yes"):
            findings.append(Finding(
                rule_id="BUDI-004", severity="high", title="Unverified OIDC email linking enabled",
                message="Permits account takeover via unverified IdP emails.",
                file=file_label, service=svc, key="OIDC_ALLOW_UNVERIFIED_EMAIL_LINKING",
                remediation="Set OIDC_ALLOW_UNVERIFIED_EMAIL_LINKING=false.", references=[BUDIBASE_REFS["DOCS_SETTINGS"]],
            ))
        bl_tokens = {t.strip() for t in env.get("BLACKLIST_IPS", "").split(",") if t.strip()}
        has_meta = any(t.startswith("169.254.169.254") or t == "169.254.0.0/16" for t in bl_tokens)
        has_loop = any(t in ("127.0.0.0/8", "127.0.0.1", "::1") for t in bl_tokens)
        if not (has_meta and has_loop):
            findings.append(Finding(
                rule_id="BUDI-005", severity="high", title="Incomplete SSRF BLACKLIST_IPS",
                message="BLACKLIST_IPS must block both cloud metadata (169.254.169.254) and loopback (127.0.0.0/8) ranges.",
                file=file_label, service=svc, key="BLACKLIST_IPS",
                remediation="Include 169.254.169.254, 127.0.0.0/8, 10.0.0.0/8, ::1 plus network egress firewalling.",
                references=[BUDIBASE_REFS["CVE-2026-31818"], BUDIBASE_REFS["DOCS_SETTINGS"]],
            ))
        for sk in ("REDIS_PASSWORD", "COUCHDB_PASSWORD"):
            if sk in env and is_placeholder_or_weak(env[sk], min_len=16):
                findings.append(Finding(
                    rule_id="BUDI-006", severity="high", title=f"Weak datastore password {sk}",
                    message=f"{sk} is weak or placeholder.",
                    file=file_label, service=svc, key=sk,
                    remediation=f"Rotate {sk} to >= 24 random chars.", references=[BUDIBASE_REFS["DOCS_DOCKER"]],
                ))

    checked_env = False
    if compose_path:
        for svc, cfg in parse_compose_services(compose_path).items():
            if not isinstance(cfg, dict):
                continue
            findings.extend(audit_container_escape(svc, cfg, cmp_label, "BUDI", BUDIBASE_REFS["DOCS_DOCKER"]))
            image = str(cfg.get("image", ""))
            if "budibase" in image.lower() or "app-service" in svc.lower() or "worker-service" in svc.lower():
                if not checked_env or "app" in svc.lower() or "budibase/apps" in image.lower():
                    check_env_block(extract_service_env(cfg, base_env, compose_path), cmp_label, svc=svc)
                    checked_env = True
                if "budibase" in image.lower():
                    tag = extract_image_tag(image)
                    if not tag or tag.lower() == "latest":
                        findings.append(Finding(
                            rule_id="BUDI-009", severity="high", title="Unpinned Budibase image tag",
                            message=f"Service '{svc}' uses unpinned image '{image}'.",
                            file=cmp_label, service=svc, key="image",
                            remediation="Pin Budibase image to >= 3.33.4.", references=[BUDIBASE_REFS["CVE-2026-35216"]],
                        ))
                    else:
                        ver = parse_semver_tuple(tag)
                        if ver and ver < (3, 33, 4, 3, 0):
                            findings.append(Finding(
                                rule_id="BUDI-007", severity="critical", title="Budibase image below 3.33.4 (RCE / SSRF)",
                                message=f"Image '{image}' is below 3.33.4 (CVE-2026-35216, CVE-2026-31818, GHSA-pqcr-jmfv-c9cp).",
                                file=cmp_label, service=svc, key="image",
                                remediation="Upgrade Budibase images to >= 3.33.4.",
                                references=[BUDIBASE_REFS["CVE-2026-35216"], BUDIBASE_REFS["CVE-2026-31818"], BUDIBASE_REFS["GHSA-pqcr"]],
                            ))
            if any(k in image.lower() or k in svc.lower() for k in ("couchdb", "redis", "minio")):
                for bind_ip, host_port in parse_exposed_ports(cfg):
                    if is_wildcard_bind(bind_ip):
                        findings.append(Finding(
                            rule_id="BUDI-008", severity="high", title="Internal datastore exposed on wildcard interface",
                            message=f"Service '{svc}' publishes port {host_port} on {bind_ip}.",
                            file=cmp_label, service=svc, key="ports",
                            remediation="Bind strictly to 127.0.0.1 / [::1] or keep internal.", references=[BUDIBASE_REFS["DOCS_DOCKER"]],
                        ))
    if env_path and not checked_env:
        check_env_block(base_env, env_label)
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("budibase-security-auditor", audit_budibase))
