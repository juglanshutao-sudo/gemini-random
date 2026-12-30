"""DocuSeal offline .env & Docker Compose security auditor."""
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

DOCUSEAL_REFS = {
    "CVE-2024-52277": "https://nvd.nist.gov/vuln/detail/cve-2024-52277",
    "GHSA-78g6": "https://github.com/docusealco/docuseal/security/advisories/GHSA-78g6-f52x-q3jx",
    "DOCS_ENV": "https://www.docuseal.com/docs/configuring-docuseal-via-environment-variables",
    "DOCS_SEC": "https://www.docuseal.com/security",
}


def audit_docuseal(env_path: Optional[pathlib.Path], compose_path: Optional[pathlib.Path]) -> List[Finding]:
    findings: List[Finding] = []
    base_env = parse_env_file(env_path) if env_path else {}
    env_label = str(env_path) if env_path else ".env"
    cmp_label = str(compose_path) if compose_path else "docker-compose.yml"

    def check_env_block(env: dict, file_label: str, svc: str = "") -> None:
        if is_placeholder_or_weak(env.get("SECRET_KEY_BASE", ""), min_len=32):
            findings.append(Finding(
                rule_id="DOCU-001",
                severity="critical",
                title="Missing or weak SECRET_KEY_BASE",
                message="Rails SECRET_KEY_BASE signs signing-session cookies and ActiveStorage URLs.",
                file=file_label, service=svc, key="SECRET_KEY_BASE",
                remediation="Generate a 64-byte hex key via `openssl rand -hex 64`.",
                references=[DOCUSEAL_REFS["DOCS_ENV"]],
            ))
        if env.get("FORCE_SSL", "true").lower() in ("false", "0", "no"):
            findings.append(Finding(
                rule_id="DOCU-002",
                severity="high",
                title="FORCE_SSL disabled",
                message="FORCE_SSL=false allows cleartext signing links and session cookies without Secure flag.",
                file=file_label, service=svc, key="FORCE_SSL",
                remediation="Set FORCE_SSL=true behind your HTTPS reverse proxy.",
                references=[DOCUSEAL_REFS["DOCS_ENV"], DOCUSEAL_REFS["DOCS_SEC"]],
            ))
        host = env.get("HOST", "")
        if host.startswith("http://"):
            findings.append(Finding(
                rule_id="DOCU-003",
                severity="high",
                title="Cleartext http:// in HOST",
                message=f"HOST='{host}' emits insecure HTTP signing URLs.",
                file=file_label, service=svc, key="HOST",
                remediation="Use a hostname without http:// or serve exclusively over HTTPS.",
                references=[DOCUSEAL_REFS["DOCS_ENV"]],
            ))
        try:
            exp_min = int(env.get("FILE_URLS_EXPIRE_MINUTES", "60"))
            if exp_min > 1440:
                findings.append(Finding(
                    rule_id="DOCU-004",
                    severity="medium",
                    title="Excessive FILE_URLS_EXPIRE_MINUTES (> 24h)",
                    message=f"Signed document URLs remain valid for {exp_min} minutes.",
                    file=file_label, service=svc, key="FILE_URLS_EXPIRE_MINUTES",
                    remediation="Keep FILE_URLS_EXPIRE_MINUTES <= 60 (or <= 1440 max).",
                    references=[DOCUSEAL_REFS["DOCS_ENV"]],
                ))
        except ValueError:
            pass
        if env.get("SMTP_AUTHENTICATION", "").lower() == "none":
            findings.append(Finding(
                rule_id="DOCU-005",
                severity="medium",
                title="Unauthenticated SMTP relay configured",
                message="SMTP_AUTHENTICATION=none risks spoofed signature-request emails.",
                file=file_label, service=svc, key="SMTP_AUTHENTICATION",
                remediation="Use authenticated TLS SMTP (plain/login with STARTTLS).",
                references=[DOCUSEAL_REFS["DOCS_ENV"]],
            ))

    if env_path and not compose_path:
        check_env_block(base_env, env_label)

    if compose_path:
        services = parse_compose_services(compose_path)
        for svc, cfg in services.items():
            if not isinstance(cfg, dict):
                continue
            image = str(cfg.get("image", ""))
            if "docuseal" in image.lower() or "docuseal" in svc.lower():
                check_env_block(extract_service_env(cfg, base_env), cmp_label, svc=svc)
                if ":" in image:
                    ver = parse_semver_tuple(image.split(":", 1)[1])
                    if ver and ver < (3, 3, 8, 0):
                        findings.append(Finding(
                            rule_id="DOCU-006",
                            severity="high",
                            title="DocuSeal image below 3.3.8 (pre-auth DoS / spoofing)",
                            message=f"Image '{image}' is below 3.3.8 (affected by GHSA-78g6-f52x-q3jx / CVE-2024-52277).",
                            file=cmp_label, service=svc, key="image",
                            remediation="Upgrade DocuSeal image to >= 3.3.8.",
                            references=[DOCUSEAL_REFS["GHSA-78g6"], DOCUSEAL_REFS["CVE-2024-52277"]],
                        ))
            if any(k in image.lower() or k in svc.lower() for k in ("postgres", "mysql", "mariadb", "redis")):
                for bind_ip, host_port in parse_exposed_ports(cfg):
                    if bind_ip in ("0.0.0.0", "::", ""):
                        findings.append(Finding(
                            rule_id="DOCU-007",
                            severity="high",
                            title="Database port exposed on 0.0.0.0",
                            message=f"Service '{svc}' exposes port {host_port} on {bind_ip}.",
                            file=cmp_label, service=svc, key="ports",
                            remediation="Bind database ports to 127.0.0.1 or remove host port mappings.",
                            references=[DOCUSEAL_REFS["DOCS_SEC"]],
                        ))
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("docuseal-security-auditor", audit_docuseal))
