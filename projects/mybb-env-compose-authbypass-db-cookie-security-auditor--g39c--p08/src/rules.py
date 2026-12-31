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
        if not is_target_service(svc_name, img, "mybb"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "MYBB-001", "HIGH", "Unpinned MyBB Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.",
                compose_name, svc["image_line"], "Pin MyBB to >= 1.8.40.",
            ))
        elif semver_lt(ver, (1, 8, 40)):
            findings.append(Finding(
                "MYBB-002", "HIGH", "Vulnerable to CVE-2026-45122 / CVE-2026-47245 (< 1.8.40)",
                f"MyBB tag '{tag}' is < 1.8.40 (calendar permission bypass & buddy list auth bypass).",
                compose_name, svc["image_line"], "Upgrade MyBB to >= 1.8.40.",
            ))

        db_pw, db_file, db_line = svc_env.get("MYBB_DB_PASS", ("", compose_name, svc["image_line"]))
        has_db_file = bool(svc_env.get("MYBB_DB_PASS_FILE", ("", "", 0))[0])
        if not has_db_file and is_weak_secret(resolve_var_ref(db_pw, svc_env), min_len=16):
            findings.append(Finding(
                "MYBB-003", "CRITICAL", "Missing or Weak MYBB_DB_PASS",
                f"Service '{svc_name}' has weak/missing MYBB_DB_PASS.",
                db_file, db_line, "Set a >= 16-char high-entropy MYBB_DB_PASS or MYBB_DB_PASS_FILE.",
            ))

        cf_val, cf_file, cf_line = svc_env.get("MYBB_COOKIE_SECURE", ("", compose_name, svc["image_line"]))
        if resolve_var_ref(cf_val, svc_env).strip().lower() in ("", "0", "false", "no", "off"):
            findings.append(Finding(
                "MYBB-004", "HIGH", "Insecure Session Cookie Flag (MYBB_COOKIE_SECURE)",
                f"Service '{svc_name}' does not enforce MYBB_COOKIE_SECURE=1.",
                cf_file, cf_line, "Set MYBB_COOKIE_SECURE=1 and serve over HTTPS.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "MYBB-005", "MEDIUM", "Public Port Exposure",
                    f"Service '{svc_name}' exposes port '{pub}' publicly.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a TLS reverse proxy.",
                ))
    return findings
