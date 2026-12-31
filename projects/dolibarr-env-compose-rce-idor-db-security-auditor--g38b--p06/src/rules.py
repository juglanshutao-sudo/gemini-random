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
        if not is_target_service(svc_name, img, "dolibarr"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "DOLI-001", "HIGH", "Unpinned Dolibarr Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.",
                compose_name, svc["image_line"], "Pin Dolibarr to >= 24.0.2.",
            ))
        else:
            if ((22, 0, 0) <= ver[:3] and semver_lt(ver, (22, 0, 5))) or (ver[:3] == (24, 0, 0) and ver[3]):
                findings.append(Finding(
                    "DOLI-002", "CRITICAL", "Vulnerable to CVE-2026-37711 (actions_addupdatedelete RCE)",
                    f"Dolibarr tag '{tag}' is affected by CVE-2026-37711 remote code execution.",
                    compose_name, svc["image_line"], "Upgrade Dolibarr 22.0.x to >= 22.0.5 or 24.x to >= 24.0.2.",
                ))
            if semver_lt(ver, (23, 0, 5)) or (ver[0] == 24 and semver_lt(ver, (24, 0, 2))):
                findings.append(Finding(
                    "DOLI-003", "HIGH", "Vulnerable to CVE-2026-149065 (api_expensereports IDOR)",
                    f"Dolibarr tag '{tag}' is affected by CVE-2026-149065 expense reports IDOR.",
                    compose_name, svc["image_line"], "Upgrade Dolibarr to >= 24.0.2.",
                ))

        db_pw, db_file, db_line = svc_env.get("DOLI_DB_PASSWORD", ("", compose_name, svc["image_line"]))
        has_db_file = bool(svc_env.get("DOLI_DB_PASSWORD_FILE", ("", "", 0))[0])
        if not has_db_file and is_weak_secret(resolve_var_ref(db_pw, svc_env), min_len=16):
            findings.append(Finding(
                "DOLI-004", "CRITICAL", "Weak or Missing DOLI_DB_PASSWORD",
                f"Service '{svc_name}' has weak/missing DOLI_DB_PASSWORD.",
                db_file, db_line, "Set a >= 16-char high-entropy DOLI_DB_PASSWORD.",
            ))

        adm_pw, ap_file, ap_line = svc_env.get("DOLI_ADMIN_PASSWORD", ("", compose_name, svc["image_line"]))
        if adm_pw and is_weak_secret(resolve_var_ref(adm_pw, svc_env), min_len=14):
            findings.append(Finding(
                "DOLI-005", "HIGH", "Weak DOLI_ADMIN_PASSWORD",
                f"Service '{svc_name}' sets weak DOLI_ADMIN_PASSWORD.",
                ap_file, ap_line, "Set a strong >= 14-char DOLI_ADMIN_PASSWORD.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "DOLI-006", "MEDIUM", "Public Port Exposure",
                    f"Service '{svc_name}' exposes port '{pub}' publicly.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a reverse proxy with WAF.",
                ))
    return findings
