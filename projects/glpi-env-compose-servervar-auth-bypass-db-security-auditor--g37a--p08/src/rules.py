import os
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
        if not is_target_service(svc_name, img, "glpi"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "GLPI-001", "HIGH", "Floating/Unpinned GLPI Image Tag",
                f"Service '{svc_name}' uses non-exact image '{img}'; pin >= 11.0.12 or >= 12.0.1.",
                compose_name, svc["image_line"], "Pin to glpi:11.0.12 or 12.0.1+.",
            ))
        else:
            maj, mino, pat, is_pre = ver
            vuln_11 = (maj < 11) or (maj == 11 and semver_lt(ver, (11, 0, 12)))
            vuln_12 = (maj == 12 and semver_lt(ver, (12, 0, 1)))
            if vuln_11 or vuln_12:
                findings.append(Finding(
                    "GLPI-002", "CRITICAL", "Vulnerable to CVE-2026-133468 (Server Variable Auth Bypass)",
                    f"GLPI '{tag}' is affected by authentication bypass via unsecured web server variables.",
                    compose_name, svc["image_line"], "Upgrade GLPI to >= 11.0.12 or >= 12.0.1.",
                ))

        db_pw_raw, pw_file, pw_line = svc_env.get("GLPI_DB_PASSWORD", ("", compose_name, svc["image_line"]))
        if is_weak_secret(resolve_var_ref(db_pw_raw, svc_env), min_len=16):
            findings.append(Finding(
                "GLPI-003", "HIGH", "Weak or Missing GLPI_DB_PASSWORD",
                f"Service '{svc_name}' uses a weak or missing database password.",
                pw_file, pw_line, "Set a >=16-character random GLPI_DB_PASSWORD.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "GLPI-004", "MEDIUM", "GLPI Directly Exposed on Public Interface",
                    f"Port '{pub}' on '{svc_name}' is exposed without loopback restriction.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a reverse proxy that strips untrusted auth headers.",
                ))
    return findings
