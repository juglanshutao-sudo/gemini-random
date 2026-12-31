import os
from typing import List
from src.engine import (
    Finding, parse_env_file, parse_compose_services, parse_image_tag,
    semver_lt, resolve_var_ref, is_public_port, is_weak_secret,
)


def audit_directory(target_dir: str) -> List[Finding]:
    findings: List[Finding] = []
    base_env = parse_env_file(os.path.join(target_dir, ".env"))
    services = parse_compose_services(os.path.join(target_dir, "docker-compose.yml"))

    for svc_name, svc in services.items():
        img = svc.get("image") or ""
        if "glpi" not in img.lower() and "glpi" not in svc_name.lower():
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "GLPI-001", "HIGH", "Floating/Unpinned GLPI Image Tag",
                f"Service '{svc_name}' uses non-exact image '{img}'; pin >= 11.0.12 or >= 12.0.1.",
                "docker-compose.yml", svc["image_line"], "Pin to glpi:11.0.12 or 12.0.1+.",
            ))
        else:
            maj, mino, pat, is_pre = ver
            vuln_11 = (maj < 11) or (maj == 11 and semver_lt(ver, (11, 0, 12)))
            vuln_12 = (maj == 12 and semver_lt(ver, (12, 0, 1)))
            if vuln_11 or vuln_12:
                findings.append(Finding(
                    "GLPI-002", "CRITICAL", "Vulnerable to CVE-2026-133468 (Server Variable Auth Bypass)",
                    f"GLPI '{tag}' is affected by authentication bypass via unsecured web server variables.",
                    "docker-compose.yml", svc["image_line"], "Upgrade GLPI to >= 11.0.12 or >= 12.0.1.",
                ))

        svc_env = dict(base_env)
        svc_env.update(svc["env"])
        db_pw_raw, pw_line = svc_env.get("GLPI_DB_PASSWORD", ("", svc["image_line"]))
        if is_weak_secret(resolve_var_ref(db_pw_raw, base_env), min_len=16):
            findings.append(Finding(
                "GLPI-003", "HIGH", "Weak or Missing GLPI_DB_PASSWORD",
                f"Service '{svc_name}' uses a weak or missing database password.",
                "docker-compose.yml", pw_line, "Set a >=16-character random GLPI_DB_PASSWORD.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "GLPI-004", "MEDIUM", "GLPI Directly Exposed on Public Interface",
                    f"Port '{pub}' on '{svc_name}' is exposed without loopback restriction.",
                    "docker-compose.yml", p["line"], "Bind to 127.0.0.1 behind a reverse proxy that strips untrusted auth headers.",
                ))
    return findings
