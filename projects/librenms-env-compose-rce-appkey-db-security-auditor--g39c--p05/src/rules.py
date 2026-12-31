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

FIXED_VERSION = (26, 8, 0)
TARGET_KEYWORD = "librenms"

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
            findings.append(Finding("LNMS-001", "HIGH", "Unpinned LibreNMS Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.", cfile, line,
                "Pin to librenms/librenms:26.8.0 or newer."))
        elif parsed is not None and semver_lt(parsed, FIXED_VERSION):
            findings.append(Finding("LNMS-002", "CRITICAL", "Vulnerable LibreNMS Version (CVE-2026-86426)",
                f"Service '{svc_name}' runs LibreNMS {tag} (< 26.8.0), vulnerable to unauthenticated RCE.", cfile, line,
                "Upgrade LibreNMS image to >= 26.8.0."))
        ak_raw, ak_file, ak_line = svc_env.get("APP_KEY", ("", cfile, line))
        ak_val = resolve_var_ref(ak_raw, svc_env)
        if not has_valid_secret_file(svc_env, "APP_KEY_FILE"):
            if not ak_val or is_weak_secret(ak_val, min_len=32, require_b64_bytes=32, strict_b64=True):
                findings.append(Finding("LNMS-003", "HIGH", "Missing or Weak LibreNMS APP_KEY",
                    f"Service '{svc_name}' lacks a valid 32-byte base64: APP_KEY.", ak_file, ak_line,
                    "Generate a 32-byte base64 key (base64:<44-char>) or mount APP_KEY_FILE."))
        db_raw, db_file, db_line = svc_env.get("DB_PASSWORD", ("", cfile, line))
        db_val = resolve_var_ref(db_raw, svc_env)
        if not has_valid_secret_file(svc_env, "DB_PASSWORD_FILE"):
            if not db_val or is_weak_secret(db_val, min_len=16):
                findings.append(Finding("LNMS-004", "HIGH", "Weak or Unset LibreNMS DB_PASSWORD",
                    f"Service '{svc_name}' has weak/unset DB_PASSWORD.", db_file, db_line,
                    "Set a high-entropy DB_PASSWORD (>= 16 chars) or mount DB_PASSWORD_FILE."))
        for pe in svc.get("ports", []):
            pub = is_public_port(pe)
            if pub:
                findings.append(Finding("LNMS-005", "MEDIUM", "LibreNMS Bound to Public Interface",
                    f"Service '{svc_name}' exposes port '{pub}' on 0.0.0.0.", cfile, pe.get("line", line),
                    "Bind to 127.0.0.1:<port>:<container_port> behind a reverse proxy."))
    return findings
