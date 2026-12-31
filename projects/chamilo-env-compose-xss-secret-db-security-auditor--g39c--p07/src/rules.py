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
        if not is_target_service(svc_name, img, "chamilo"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "CHAM-001", "HIGH", "Unpinned Chamilo LMS Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.",
                compose_name, svc["image_line"], "Pin Chamilo LMS to >= 2.0.3.",
            ))
        elif semver_lt(ver, (2, 0, 3)):
            findings.append(Finding(
                "CHAM-002", "HIGH", "Vulnerable to CVE-2026-54747 (Stored XSS in Course Description)",
                f"Chamilo tag '{tag}' is < 2.0.3 and vulnerable to CVE-2026-54747.",
                compose_name, svc["image_line"], "Upgrade Chamilo LMS to >= 2.0.3.",
            ))

        sec_raw, sec_file, sec_line = svc_env.get("APP_SECRET", ("", compose_name, svc["image_line"]))
        has_sec_file = bool(svc_env.get("APP_SECRET_FILE", ("", "", 0))[0])
        if not has_sec_file and is_weak_secret(resolve_var_ref(sec_raw, svc_env), min_len=32):
            findings.append(Finding(
                "CHAM-003", "CRITICAL", "Missing or Weak APP_SECRET",
                f"Service '{svc_name}' has weak/missing APP_SECRET.",
                sec_file, sec_line, "Set a >= 32-char high-entropy APP_SECRET or APP_SECRET_FILE.",
            ))

        dbg_val, dbg_file, dbg_line = svc_env.get("APP_DEBUG", ("", compose_name, svc["image_line"]))
        if resolve_var_ref(dbg_val, svc_env).strip().lower() in ("1", "true", "yes", "on"):
            findings.append(Finding(
                "CHAM-004", "HIGH", "Production APP_DEBUG Enabled",
                f"Service '{svc_name}' enables APP_DEBUG=1/true.",
                dbg_file, dbg_line, "Set APP_DEBUG=0 and APP_ENV=prod.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "CHAM-005", "MEDIUM", "Public Port Exposure",
                    f"Service '{svc_name}' exposes port '{pub}' publicly.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a TLS reverse proxy.",
                ))
    return findings
