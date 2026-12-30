"""DocuSeal offline .env & Docker Compose security auditor (V2 hardened)."""
from __future__ import annotations
import pathlib
from typing import List, Optional
from urllib.parse import urlparse
from .engine import (
    Finding, audit_container_escape, extract_image_tag, extract_service_env,
    is_placeholder_or_weak, is_wildcard_bind, parse_compose_services,
    parse_env_file, parse_exposed_ports, parse_semver_tuple, run_cli,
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
                rule_id="DOCU-001", severity="critical", title="Missing or weak SECRET_KEY_BASE",
                message="Rails SECRET_KEY_BASE signs session cookies and ActiveStorage URLs.",
                file=file_label, service=svc, key="SECRET_KEY_BASE",
                remediation="Generate via `openssl rand -hex 64`.", references=[DOCUSEAL_REFS["DOCS_ENV"]],
            ))
        if env.get("FORCE_SSL", "true").lower() in ("false", "0", "no"):
            findings.append(Finding(
                rule_id="DOCU-002", severity="high", title="FORCE_SSL disabled",
                message="FORCE_SSL=false permits cleartext signing links and non-Secure cookies.",
                file=file_label, service=svc, key="FORCE_SSL",
                remediation="Set FORCE_SSL=true behind HTTPS.", references=[DOCUSEAL_REFS["DOCS_ENV"], DOCUSEAL_REFS["DOCS_SEC"]],
            ))
        host = env.get("HOST", "").strip()
        if host.lower().startswith("http://"):
            findings.append(Finding(
                rule_id="DOCU-003", severity="high", title="Cleartext http:// in HOST",
                message="HOST uses plaintext http:// scheme (value redacted).",
                file=file_label, service=svc, key="HOST",
                remediation="Use bare hostname or https://.", references=[DOCUSEAL_REFS["DOCS_ENV"]],
            ))
        raw_exp = env.get("FILE_URLS_EXPIRE_MINUTES", "60").strip()
        try:
            exp_min = int(raw_exp)
            if exp_min <= 0 or exp_min > 1440:
                findings.append(Finding(
                    rule_id="DOCU-004", severity="medium", title="Unsafe FILE_URLS_EXPIRE_MINUTES",
                    message=f"FILE_URLS_EXPIRE_MINUTES={exp_min} must be within 1..1440 minutes.",
                    file=file_label, service=svc, key="FILE_URLS_EXPIRE_MINUTES",
                    remediation="Set FILE_URLS_EXPIRE_MINUTES between 5 and 1440.", references=[DOCUSEAL_REFS["DOCS_ENV"]],
                ))
        except ValueError:
            findings.append(Finding(
                rule_id="DOCU-004", severity="medium", title="Malformed FILE_URLS_EXPIRE_MINUTES",
                message="FILE_URLS_EXPIRE_MINUTES is not a valid integer.",
                file=file_label, service=svc, key="FILE_URLS_EXPIRE_MINUTES",
                remediation="Set an integer between 5 and 1440.", references=[DOCUSEAL_REFS["DOCS_ENV"]],
            ))
        if (
            env.get("SMTP_AUTHENTICATION", "").lower() == "none"
            or env.get("SMTP_ENABLE_STARTTLS_AUTO", "true").lower() in ("false", "0", "no")
            or env.get("SMTP_OPENSSL_VERIFY_MODE", "").lower() == "none"
        ):
            findings.append(Finding(
                rule_id="DOCU-005", severity="medium", title="Insecure SMTP authentication or TLS verification",
                message="SMTP relay lacks authentication, STARTTLS, or certificate verification.",
                file=file_label, service=svc, key="SMTP_*",
                remediation="Require authenticated STARTTLS with peer certificate verification.", references=[DOCUSEAL_REFS["DOCS_ENV"]],
            ))
        # SSRF guard on configured webhook/callback URLs
        for wk in ("WEBHOOK_URL", "CALLBACK_URL"):
            if wk in env and env[wk].strip():
                wh = (urlparse(env[wk].strip()).hostname or "").lower()
                if wh in ("169.254.169.254", "localhost", "127.0.0.1", "::1", "metadata.google.internal"):
                    findings.append(Finding(
                        rule_id="DOCU-008", severity="high", title=f"SSRF-prone internal target in {wk}",
                        message=f"{wk} points to loopback or cloud metadata host '{wh}'.",
                        file=file_label, service=svc, key=wk,
                        remediation="Point webhooks strictly to verified external HTTPS endpoints.", references=[DOCUSEAL_REFS["DOCS_SEC"]],
                    ))

    checked_env = False
    if compose_path:
        for svc, cfg in parse_compose_services(compose_path).items():
            if not isinstance(cfg, dict):
                continue
            findings.extend(audit_container_escape(svc, cfg, cmp_label, "DOCU", DOCUSEAL_REFS["DOCS_SEC"]))
            image = str(cfg.get("image", ""))
            if "docuseal" in image.lower() or "docuseal" in svc.lower():
                check_env_block(extract_service_env(cfg, base_env, compose_path), cmp_label, svc=svc)
                checked_env = True
                tag = extract_image_tag(image)
                if not tag or tag.lower() == "latest":
                    findings.append(Finding(
                        rule_id="DOCU-009", severity="high", title="Unpinned DocuSeal image tag",
                        message=f"Service '{svc}' uses unpinned image '{image}'.",
                        file=cmp_label, service=svc, key="image",
                        remediation="Pin DocuSeal image to >= 3.3.8.", references=[DOCUSEAL_REFS["GHSA-78g6"]],
                    ))
                else:
                    ver = parse_semver_tuple(tag)
                    if ver and ver < (3, 3, 8, 3, 0):
                        findings.append(Finding(
                            rule_id="DOCU-006", severity="high", title="DocuSeal image below 3.3.8",
                            message=f"Image '{image}' is below 3.3.8 (GHSA-78g6-f52x-q3jx / CVE-2024-52277).",
                            file=cmp_label, service=svc, key="image",
                            remediation="Upgrade DocuSeal image to >= 3.3.8.",
                            references=[DOCUSEAL_REFS["GHSA-78g6"], DOCUSEAL_REFS["CVE-2024-52277"]],
                        ))
            if any(k in image.lower() or k in svc.lower() for k in ("postgres", "mysql", "mariadb", "redis")):
                for bind_ip, host_port in parse_exposed_ports(cfg):
                    if is_wildcard_bind(bind_ip):
                        findings.append(Finding(
                            rule_id="DOCU-007", severity="high", title="Database exposed on wildcard interface",
                            message=f"Service '{svc}' exposes port {host_port} on {bind_ip}.",
                            file=cmp_label, service=svc, key="ports",
                            remediation="Bind strictly to 127.0.0.1 / [::1] or keep internal.", references=[DOCUSEAL_REFS["DOCS_SEC"]],
                        ))
    if env_path and not checked_env:
        check_env_block(base_env, env_label)
    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("docuseal-security-auditor", audit_docuseal))
