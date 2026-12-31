import os
from typing import List
from src.engine import (
    Finding, find_compose_file, parse_env_file, parse_compose_services, load_service_env,
    is_target_service, parse_image_tag, semver_lt, resolve_var_ref, is_public_port, is_weak_secret,
)


def _is_moodle_26045_vuln(ver):
    major, minor, patch, pre = ver
    if (major, minor) == (5, 1):
        return semver_lt(ver, (5, 1, 2))
    if (major, minor) == (5, 0):
        return semver_lt(ver, (5, 0, 5))
    if (major, minor) == (4, 5):
        return semver_lt(ver, (4, 5, 9))
    return (major, minor) < (4, 5)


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
        if not is_target_service(svc_name, img, "moodle"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "MOODLE-001", "HIGH", "Unpinned Moodle Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.",
                compose_name, svc["image_line"], "Pin Moodle to >= 5.1.2, >= 5.0.5, or >= 4.5.9.",
            ))
        elif _is_moodle_26045_vuln(ver):
            findings.append(Finding(
                "MOODLE-002", "CRITICAL", "Vulnerable to CVE-2026-26045 (Backup Restore RCE)",
                f"Moodle tag '{tag}' is vulnerable to MSA-26-0001 / CVE-2026-26045 (also review CVE-2026-102580 / CVE-2026-102583).",
                compose_name, svc["image_line"], "Upgrade Moodle to >= 5.1.2, >= 5.0.5, or >= 4.5.9.",
            ))

        pw_raw, pw_file, pw_line = svc_env.get("MOODLE_DATABASE_PASSWORD", ("", compose_name, svc["image_line"]))
        has_pw_file = bool(svc_env.get("MOODLE_DATABASE_PASSWORD_FILE", ("", "", 0))[0])
        if not has_pw_file and is_weak_secret(resolve_var_ref(pw_raw, svc_env), min_len=16):
            findings.append(Finding(
                "MOODLE-003", "CRITICAL", "Weak or Missing MOODLE_DATABASE_PASSWORD",
                f"Service '{svc_name}' has weak/missing database password.",
                pw_file, pw_line, "Set a >= 16-char high-entropy MOODLE_DATABASE_PASSWORD.",
            ))

        admin_pw, ap_file, ap_line = svc_env.get("MOODLE_PASSWORD", ("", compose_name, svc["image_line"]))
        if admin_pw and is_weak_secret(resolve_var_ref(admin_pw, svc_env), min_len=14):
            findings.append(Finding(
                "MOODLE-004", "HIGH", "Weak Initial MOODLE_PASSWORD",
                f"Service '{svc_name}' sets a weak initial Moodle admin password.",
                ap_file, ap_line, "Use a strong >= 14-char password or remove bootstrap password after install.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "MOODLE-005", "MEDIUM", "Public Port Exposure",
                    f"Service '{svc_name}' exposes port '{pub}' on all interfaces.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a TLS reverse proxy.",
                ))
    return findings
