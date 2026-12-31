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

TARGET_KEYWORD = "suitecrm"

def _is_suitecrm_vulnerable(parsed):
    maj, mino, pat, is_pre = parsed
    if maj < 7:
        return True
    if maj == 7:
        return semver_lt(parsed, (7, 15, 2))
    if maj == 8:
        return semver_lt(parsed, (8, 10, 2))
    return False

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
            findings.append(Finding("SCRM-001", "HIGH", "Unpinned SuiteCRM Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.", cfile, line,
                "Pin to SuiteCRM >= 7.15.2 or >= 8.10.2."))
        elif parsed is not None and _is_suitecrm_vulnerable(parsed):
            findings.append(Finding("SCRM-002", "CRITICAL", "Vulnerable SuiteCRM Version (CVE-2026-63213 / CVE-2026-63215)",
                f"Service '{svc_name}' runs SuiteCRM {tag}, vulnerable to Upgrade Wizard path traversal and REST API blind SQLi.", cfile, line,
                "Upgrade SuiteCRM to >= 7.15.2 (7.x) or >= 8.10.2 (8.x)."))
        sec_raw, sf, sl = svc_env.get("APP_SECRET", ("", cfile, line))
        sec_val = resolve_var_ref(sec_raw, svc_env)
        if not has_valid_secret_file(svc_env, "APP_SECRET_FILE"):
            if not sec_val or is_weak_secret(sec_val, min_len=32):
                findings.append(Finding("SCRM-003", "HIGH", "Missing or Weak SuiteCRM APP_SECRET",
                    f"Service '{svc_name}' has weak/unset APP_SECRET.", sf, sl,
                    "Set a 32+ char high-entropy APP_SECRET or mount APP_SECRET_FILE."))
        db_raw, df, dl = svc_env.get("SUITECRM_DATABASE_PASSWORD", svc_env.get("DB_PASSWORD", ("", cfile, line)))
        db_val = resolve_var_ref(db_raw, svc_env)
        if not has_valid_secret_file(svc_env, "SUITECRM_DATABASE_PASSWORD_FILE"):
            if not db_val or is_weak_secret(db_val, min_len=16):
                findings.append(Finding("SCRM-004", "HIGH", "Weak or Unset SuiteCRM DB Password",
                    f"Service '{svc_name}' has weak/unset SUITECRM_DATABASE_PASSWORD.", df, dl,
                    "Set a >=16-char high-entropy SUITECRM_DATABASE_PASSWORD or mount *_FILE."))
        for pe in svc.get("ports", []):
            pub = is_public_port(pe)
            if pub:
                findings.append(Finding("SCRM-005", "MEDIUM", "SuiteCRM Bound to Public Interface",
                    f"Service '{svc_name}' exposes port '{pub}' on 0.0.0.0.", cfile, pe.get("line", line),
                    "Bind to 127.0.0.1:<port>:<container_port> behind a reverse proxy."))
    return findings
