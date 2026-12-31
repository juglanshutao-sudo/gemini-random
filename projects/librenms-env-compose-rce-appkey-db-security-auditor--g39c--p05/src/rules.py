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
        if not is_target_service(svc_name, img, "librenms"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "LNMS-001", "HIGH", "Unpinned LibreNMS Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.",
                compose_name, svc["image_line"], "Pin LibreNMS to >= 26.8.0.",
            ))
        elif semver_lt(ver, (26, 8, 0)):
            findings.append(Finding(
                "LNMS-002", "CRITICAL", "Vulnerable to CVE-2026-86426 (Unauthenticated RCE)",
                f"LibreNMS tag '{tag}' is < 26.8.0 and vulnerable to unauthenticated RCE (CVE-2026-86426).",
                compose_name, svc["image_line"], "Upgrade LibreNMS to >= 26.8.0 immediately.",
            ))

        ak_raw, ak_file, ak_line = svc_env.get("APP_KEY", ("", compose_name, svc["image_line"]))
        has_ak_file = bool(svc_env.get("APP_KEY_FILE", ("", "", 0))[0])
        if not has_ak_file and is_weak_secret(resolve_var_ref(ak_raw, svc_env), min_len=32, require_b64_bytes=32):
            findings.append(Finding(
                "LNMS-003", "CRITICAL", "Missing or Weak Laravel APP_KEY",
                f"Service '{svc_name}' has weak/missing APP_KEY.",
                ak_file, ak_line, "Generate a 32-byte base64 APP_KEY (base64:... or APP_KEY_FILE).",
            ))

        db_pw, db_file, db_line = svc_env.get("DB_PASSWORD", ("", compose_name, svc["image_line"]))
        has_db_file = bool(svc_env.get("DB_PASSWORD_FILE", ("", "", 0))[0])
        if not has_db_file and is_weak_secret(resolve_var_ref(db_pw, svc_env), min_len=16):
            findings.append(Finding(
                "LNMS-004", "HIGH", "Missing or Weak DB_PASSWORD",
                f"Service '{svc_name}' has weak/missing DB_PASSWORD.",
                db_file, db_line, "Set a >= 16-char high-entropy DB_PASSWORD or DB_PASSWORD_FILE.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "LNMS-005", "MEDIUM", "Public Port Exposure",
                    f"Service '{svc_name}' exposes port '{pub}' on all interfaces.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a TLS reverse proxy.",
                ))
    return findings
