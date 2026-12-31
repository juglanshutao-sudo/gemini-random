import os
import re
from typing import List
from src.engine import (
    Finding, find_compose_file, parse_env_file, parse_compose_services, load_service_env,
    is_target_service, parse_image_tag, semver_lt, resolve_var_ref, is_public_port, is_weak_secret,
)


def audit_directory(target_dir: str) -> List[Finding]:
    findings: List[Finding] = []
    compose_name = find_compose_file(target_dir)
    if not compose_name:
        return findings
    base_env = parse_env_file(os.path.join(target_dir, ".env"), label=".env")
    services = parse_compose_services(target_dir, compose_name)

    for svc_name, svc in services.items():
        svc_env = load_service_env(target_dir, base_env, svc)
        img = resolve_var_ref(svc.get("image") or "", svc_env)
        if not is_target_service(svc_name, img, "kimai"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "KIMAI-001", "HIGH", "Unpinned Kimai Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.",
                compose_name, svc["image_line"], "Pin Kimai to >= 2.56.0.",
            ))
        elif semver_lt(ver, (2, 56, 0)):
            findings.append(Finding(
                "KIMAI-002", "CRITICAL", "Vulnerable to CVE-2026-80198 (Twig Template Secret Exfiltration)",
                f"Kimai tag '{tag}' is < 2.56.0 and vulnerable to CVE-2026-80198 (CVSS 8.7).",
                compose_name, svc["image_line"], "Upgrade Kimai to >= 2.56.0 and rotate LDAP/SAML/DB secrets.",
            ))

        sec_raw, sec_file, sec_line = svc_env.get("APP_SECRET", ("", compose_name, svc["image_line"]))
        has_sec_file = bool(svc_env.get("APP_SECRET_FILE", ("", "", 0))[0])
        if not has_sec_file and is_weak_secret(resolve_var_ref(sec_raw, svc_env), min_len=32):
            findings.append(Finding(
                "KIMAI-003", "CRITICAL", "Missing or Weak APP_SECRET",
                f"Service '{svc_name}' has weak/missing Symfony APP_SECRET.",
                sec_file, sec_line, "Set a >= 32-char high-entropy APP_SECRET or APP_SECRET_FILE.",
            ))

        db_url, du_file, du_line = svc_env.get("DATABASE_URL", ("", compose_name, svc["image_line"]))
        db_val = resolve_var_ref(db_url, svc_env)
        m = re.match(r"^[a-z0-9+.-]+://[^:/@]+:([^@]+)@", db_val, re.I)
        if m and is_weak_secret(m.group(1), min_len=14):
            findings.append(Finding(
                "KIMAI-004", "HIGH", "Weak Database Password in DATABASE_URL",
                f"Service '{svc_name}' embeds a weak password in DATABASE_URL.",
                du_file, du_line, "Use a >= 14-char high-entropy database password.",
            ))

        admin_pw, ap_file, ap_line = svc_env.get("ADMINPASS", ("", compose_name, svc["image_line"]))
        if admin_pw and is_weak_secret(resolve_var_ref(admin_pw, svc_env), min_len=14):
            findings.append(Finding(
                "KIMAI-005", "HIGH", "Weak Bootstrap ADMINPASS",
                f"Service '{svc_name}' defines a weak ADMINPASS.",
                ap_file, ap_line, "Use a strong >= 14-char ADMINPASS or remove after bootstrap.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "KIMAI-006", "MEDIUM", "Public Port Exposure",
                    f"Service '{svc_name}' exposes port '{pub}' publicly.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a TLS reverse proxy.",
                ))
    return findings
