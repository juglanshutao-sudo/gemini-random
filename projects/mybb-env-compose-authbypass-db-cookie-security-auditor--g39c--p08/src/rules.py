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

FIXED_VERSION = (1, 8, 40)
TARGET_KEYWORD = "mybb"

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
            findings.append(Finding("MYBB-001", "HIGH", "Unpinned MyBB Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.", cfile, line,
                "Pin to mybb/mybb:1.8.40 or newer."))
        elif parsed is not None and semver_lt(parsed, FIXED_VERSION):
            findings.append(Finding("MYBB-002", "CRITICAL", "Vulnerable MyBB Version (CVE-2026-45122 / CVE-2026-47245)",
                f"Service '{svc_name}' runs MyBB {tag} (< 1.8.40).", cfile, line,
                "Upgrade MyBB image to >= 1.8.40."))
        db_type = resolve_var_ref(svc_env.get("MYBB_DB_TYPE", ("", "", 0))[0], svc_env).strip().lower()
        if db_type not in ("sqlite", "sqlite3") and not has_valid_secret_file(svc_env, "MYBB_DB_PASS_FILE"):
            pw_raw, pf, pl = svc_env.get("MYBB_DB_PASS", ("", cfile, line))
            pw_val = resolve_var_ref(pw_raw, svc_env)
            if not pw_val or is_weak_secret(pw_val, min_len=16):
                findings.append(Finding("MYBB-003", "HIGH", "Weak or Unset MyBB DB Password",
                    f"Service '{svc_name}' has weak/unset MYBB_DB_PASS.", pf, pl,
                    "Set a >=16-char high-entropy MYBB_DB_PASS or mount MYBB_DB_PASS_FILE."))
        ck_raw, cf, cl = svc_env.get("MYBB_COOKIE_SECURE", ("", cfile, line))
        ck_val = resolve_var_ref(ck_raw, svc_env).strip().lower()
        if ck_val not in ("1", "true", "yes", "on"):
            findings.append(Finding("MYBB-004", "MEDIUM", "MyBB Secure Cookie Flag Not Explicitly Enabled",
                f"Service '{svc_name}' has MYBB_COOKIE_SECURE='{ck_val}' (must be 1/true).", cf, cl,
                "Set MYBB_COOKIE_SECURE=1 behind HTTPS."))
        for pe in svc.get("ports", []):
            pub = is_public_port(pe)
            if pub:
                findings.append(Finding("MYBB-005", "MEDIUM", "MyBB Bound to Public Interface",
                    f"Service '{svc_name}' exposes port '{pub}' on 0.0.0.0.", cfile, pe.get("line", line),
                    "Bind to 127.0.0.1:<port>:<container_port> behind a reverse proxy."))
    return findings
