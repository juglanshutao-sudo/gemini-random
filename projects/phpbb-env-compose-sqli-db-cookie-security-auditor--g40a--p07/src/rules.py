from __future__ import annotations
import os, re
from urllib.parse import unquote
from typing import List
from engine import (
    Finding, find_compose_file, parse_env_file, parse_compose_services,
    load_service_env, resolve_var_ref, has_valid_secret_file,
    is_target_service, parse_image_tag, semver_lt, is_weak_secret, is_public_port,
)

def _load_ctx(target_dir: str):
    compose = find_compose_file(target_dir)
    env_path = os.path.join(target_dir, ".env")
    base_env = parse_env_file(env_path, ".env") if os.path.isfile(env_path) else {}
    services = parse_compose_services(target_dir, compose) if compose else {}
    return compose or "docker-compose.yml", base_env, services

FIXED_VERSION = (3, 3, 11)
TARGET_KEYWORD = "phpbb"

def audit_directory(target_dir: str) -> List[Finding]:
    findings: List[Finding] = []
    cfile, base_env, services = _load_ctx(target_dir)
    for svc_name, svc in services.items():
        img = resolve_var_ref(svc.get("image", ""), base_env)
        if not is_target_service(svc_name, img, TARGET_KEYWORD):
            continue
        svc_env = load_service_env(target_dir, base_env, svc)
        line = svc.get("image_line", svc.get("line", 1))
        tag, parsed = parse_image_tag(img)
        if tag in ("latest", "") or (parsed is None and tag != "@sha256"):
            findings.append(Finding("PHPBB-001", "HIGH", "Unpinned phpBB Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.", cfile, line,
                "Pin to phpBB >= 3.3.11."))
        elif parsed is not None and semver_lt(parsed, FIXED_VERSION):
            findings.append(Finding("PHPBB-002", "CRITICAL", "Vulnerable phpBB Version (CVE-2026-48613)",
                f"Service '{svc_name}' runs phpBB {tag} (< 3.3.11), vulnerable to profile migration SQL injection.", cfile, line,
                "Upgrade phpBB image to >= 3.3.11."))
        db_type = resolve_var_ref(svc_env.get("PHPBB_DATABASE_TYPE", ("", "", 0))[0], svc_env).strip().lower()
        if db_type not in ("sqlite", "sqlite3") and not has_valid_secret_file(svc_env, "PHPBB_DATABASE_PASSWORD_FILE"):
            pw_raw, pf, pl = svc_env.get("PHPBB_DATABASE_PASSWORD", ("", cfile, line))
            pw_val = resolve_var_ref(pw_raw, svc_env)
            if not pw_val or is_weak_secret(pw_val, min_len=16):
                findings.append(Finding("PHPBB-003", "HIGH", "Weak or Unset phpBB DB Password",
                    f"Service '{svc_name}' has weak/unset PHPBB_DATABASE_PASSWORD.", pf, pl,
                    "Set a >=16-char high-entropy PHPBB_DATABASE_PASSWORD or mount *_FILE."))
        ck_raw, cf, cl = svc_env.get("PHPBB_COOKIE_SECURE", ("", cfile, line))
        ck_val = resolve_var_ref(ck_raw, svc_env).strip().lower()
        if ck_val not in ("1", "true", "yes", "on"):
            findings.append(Finding("PHPBB-004", "MEDIUM", "phpBB Secure Cookie Flag Not Explicitly Enabled",
                f"Service '{svc_name}' has PHPBB_COOKIE_SECURE='{ck_val}'.", cf, cl,
                "Set PHPBB_COOKIE_SECURE=1 behind HTTPS."))
        for pe in svc.get("ports", []):
            pub = is_public_port(pe)
            if pub:
                findings.append(Finding("PHPBB-005", "MEDIUM", "phpBB Bound to Public Interface",
                    f"Service '{svc_name}' exposes port '{pub}' on 0.0.0.0.", cfile, pe.get("line", line),
                    "Bind to 127.0.0.1:<port>:<container_port> behind a reverse proxy."))
    return findings
