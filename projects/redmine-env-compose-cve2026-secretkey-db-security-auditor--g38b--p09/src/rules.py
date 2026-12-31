import os
from typing import List
from src.engine import (
    Finding, find_compose_file, parse_env_file, parse_compose_services, load_service_env,
    is_target_service, parse_image_tag, semver_lt, resolve_var_ref, is_public_port, is_weak_secret,
)


def _is_redmine_2026_12_vuln(ver):
    major, minor, patch, pre = ver
    if (major, minor) == (7, 0):
        return semver_lt(ver, (7, 0, 4))
    if (major, minor) == (6, 1):
        return semver_lt(ver, (6, 1, 7))
    if (major, minor) == (6, 0):
        return semver_lt(ver, (6, 0, 13))
    return (major, minor) < (6, 0)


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
        if not is_target_service(svc_name, img, "redmine"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "REDM-001", "HIGH", "Unpinned Redmine Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.",
                compose_name, svc["image_line"], "Pin Redmine to >= 7.0.4, >= 6.1.7, or >= 6.0.13.",
            ))
        elif _is_redmine_2026_12_vuln(ver):
            findings.append(Finding(
                "REDM-002", "CRITICAL", "Vulnerable to Redmine Dec-2026 Advisory (CVE-2026-143972 & Critical #44732/#44737)",
                f"Redmine tag '{tag}' misses the Dec-2026 security release (7.0.4 / 6.1.7 / 6.0.13).",
                compose_name, svc["image_line"], "Upgrade Redmine to >= 7.0.4, >= 6.1.7, or >= 6.0.13.",
            ))

        sk_raw, sk_file, sk_line = svc_env.get("REDMINE_SECRET_KEY_BASE", ("", compose_name, svc["image_line"]))
        has_sk_file = bool(svc_env.get("REDMINE_SECRET_KEY_BASE_FILE", ("", "", 0))[0])
        if not has_sk_file and is_weak_secret(resolve_var_ref(sk_raw, svc_env), min_len=32):
            findings.append(Finding(
                "REDM-003", "CRITICAL", "Missing or Weak REDMINE_SECRET_KEY_BASE",
                f"Service '{svc_name}' has weak/missing REDMINE_SECRET_KEY_BASE.",
                sk_file, sk_line, "Generate a >= 32-char high-entropy REDMINE_SECRET_KEY_BASE.",
            ))

        db_pw, db_file, db_line = svc_env.get("REDMINE_DB_PASSWORD", ("", compose_name, svc["image_line"]))
        has_db_file = bool(svc_env.get("REDMINE_DB_PASSWORD_FILE", ("", "", 0))[0])
        is_sqlite = bool(svc_env.get("REDMINE_DB_SQLITE", ("", "", 0))[0])
        if not has_db_file and not is_sqlite and is_weak_secret(resolve_var_ref(db_pw, svc_env), min_len=16):
            findings.append(Finding(
                "REDM-004", "CRITICAL", "Missing or Weak REDMINE_DB_PASSWORD",
                f"Service '{svc_name}' has weak/missing REDMINE_DB_PASSWORD.",
                db_file, db_line, "Set a >= 16-char high-entropy REDMINE_DB_PASSWORD.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "REDM-005", "MEDIUM", "Public Port Exposure",
                    f"Service '{svc_name}' exposes port '{pub}' publicly.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a TLS reverse proxy.",
                ))
    return findings
