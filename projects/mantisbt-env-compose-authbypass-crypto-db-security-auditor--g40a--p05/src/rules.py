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

FIXED_VERSION = (2, 28, 4)
TARGET_KEYWORD = "mantisbt"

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
            findings.append(Finding("MANTIS-001", "HIGH", "Unpinned MantisBT Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.", cfile, line,
                "Pin to a patched MantisBT release >= 2.28.4."))
        elif parsed is not None and semver_lt(parsed, FIXED_VERSION):
            findings.append(Finding("MANTIS-002", "CRITICAL", "Vulnerable MantisBT Version (CVE-2026-47156)",
                f"Service '{svc_name}' runs MantisBT {tag} (< 2.28.4), vulnerable to SOAP API auth bypass.", cfile, line,
                "Upgrade MantisBT image to >= 2.28.4 (or 2.29.0+)."))
        salt_raw, sf, sl = svc_env.get("MANTIS_CRYPTO_MASTER_SALT", ("", cfile, line))
        salt_val = resolve_var_ref(salt_raw, svc_env)
        if not has_valid_secret_file(svc_env, "MANTIS_CRYPTO_MASTER_SALT_FILE"):
            if not salt_val or is_weak_secret(salt_val, min_len=32):
                findings.append(Finding("MANTIS-003", "HIGH", "Missing or Weak MANTIS_CRYPTO_MASTER_SALT",
                    f"Service '{svc_name}' lacks a strong 32+ char MANTIS_CRYPTO_MASTER_SALT.", sf, sl,
                    "Set a 32+ char high-entropy MANTIS_CRYPTO_MASTER_SALT or mount *_FILE."))
        db_raw, df, dl = svc_env.get("MANTIS_DB_PASSWORD", svc_env.get("MYSQL_PASSWORD", ("", cfile, line)))
        db_val = resolve_var_ref(db_raw, svc_env)
        if not has_valid_secret_file(svc_env, "MANTIS_DB_PASSWORD_FILE"):
            if not db_val or is_weak_secret(db_val, min_len=16):
                findings.append(Finding("MANTIS-004", "HIGH", "Weak or Unset MantisBT DB Password",
                    f"Service '{svc_name}' has weak/unset MANTIS_DB_PASSWORD.", df, dl,
                    "Set a >=16-char high-entropy MANTIS_DB_PASSWORD or mount MANTIS_DB_PASSWORD_FILE."))
        for pe in svc.get("ports", []):
            pub = is_public_port(pe)
            if pub:
                findings.append(Finding("MANTIS-005", "MEDIUM", "MantisBT Bound to Public Interface",
                    f"Service '{svc_name}' exposes port '{pub}' on 0.0.0.0.", cfile, pe.get("line", line),
                    "Bind to 127.0.0.1:<port>:<container_port> behind a reverse proxy."))
    return findings
