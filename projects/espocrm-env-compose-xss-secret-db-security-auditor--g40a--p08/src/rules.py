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

FIXED_VERSION = (9, 3, 9)
TARGET_KEYWORD = "espocrm"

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
            findings.append(Finding("ESPO-001", "HIGH", "Unpinned EspoCRM Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.", cfile, line,
                "Pin to espocrm/espocrm:9.3.9 or newer."))
        elif parsed is not None and semver_lt(parsed, FIXED_VERSION):
            findings.append(Finding("ESPO-002", "HIGH", "Vulnerable EspoCRM Version (CVE-2026-53575)",
                f"Service '{svc_name}' runs EspoCRM {tag} (< 9.3.9), vulnerable to stored XSS via CSP nonce injection.", cfile, line,
                "Upgrade EspoCRM image to >= 9.3.9."))
        sec_raw, sf, sl = svc_env.get("ESPOCRM_CONFIG_PASSWORD_SALT", svc_env.get("ESPOCRM_CRYPT_KEY", ("", cfile, line)))
        sec_val = resolve_var_ref(sec_raw, svc_env)
        if not has_valid_secret_file(svc_env, "ESPOCRM_CRYPT_KEY_FILE"):
            if not sec_val or is_weak_secret(sec_val, min_len=32):
                findings.append(Finding("ESPO-003", "HIGH", "Missing or Weak EspoCRM Crypt/Salt Secret",
                    f"Service '{svc_name}' has weak/unset ESPOCRM_CRYPT_KEY / PASSWORD_SALT.", sf, sl,
                    "Set a 32+ char high-entropy ESPOCRM_CRYPT_KEY or mount ESPOCRM_CRYPT_KEY_FILE."))
        db_raw, df, dl = svc_env.get("ESPOCRM_DATABASE_PASSWORD", ("", cfile, line))
        db_val = resolve_var_ref(db_raw, svc_env)
        if not has_valid_secret_file(svc_env, "ESPOCRM_DATABASE_PASSWORD_FILE"):
            if not db_val or is_weak_secret(db_val, min_len=16):
                findings.append(Finding("ESPO-004", "HIGH", "Weak or Unset EspoCRM DB Password",
                    f"Service '{svc_name}' has weak/unset ESPOCRM_DATABASE_PASSWORD.", df, dl,
                    "Set a >=16-char high-entropy ESPOCRM_DATABASE_PASSWORD or mount *_FILE."))
        for pe in svc.get("ports", []):
            pub = is_public_port(pe)
            if pub:
                findings.append(Finding("ESPO-005", "MEDIUM", "EspoCRM Bound to Public Interface",
                    f"Service '{svc_name}' exposes port '{pub}' on 0.0.0.0.", cfile, pe.get("line", line),
                    "Bind to 127.0.0.1:<port>:<container_port> behind a reverse proxy."))
    return findings
