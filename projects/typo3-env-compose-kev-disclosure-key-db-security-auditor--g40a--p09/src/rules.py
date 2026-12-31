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

TARGET_KEYWORD = "typo3"

def _is_typo3_vulnerable(parsed):
    maj, mino, pat, is_pre = parsed
    if maj < 13:
        return True
    if maj == 13:
        return semver_lt(parsed, (13, 4, 40))
    if maj == 14:
        return semver_lt(parsed, (14, 3, 12))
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
            findings.append(Finding("TYPO3-001", "HIGH", "Unpinned TYPO3 Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.", cfile, line,
                "Pin to TYPO3 >= 13.4.40 (LTS) or >= 14.3.12."))
        elif parsed is not None and _is_typo3_vulnerable(parsed):
            findings.append(Finding("TYPO3-002", "CRITICAL", "Vulnerable TYPO3 Version (CVE-2026-125160 CISA KEV)",
                f"Service '{svc_name}' runs TYPO3 {tag}, actively exploited upload disclosure / XSS flaw.", cfile, line,
                "Upgrade TYPO3 CMS to >= 13.4.40 LTS or >= 14.3.12."))
        ek_raw, ef, el = svc_env.get("TYPO3_ENCRYPTION_KEY", ("", cfile, line))
        ek_val = resolve_var_ref(ek_raw, svc_env)
        if not has_valid_secret_file(svc_env, "TYPO3_ENCRYPTION_KEY_FILE"):
            if not ek_val or is_weak_secret(ek_val, min_len=32):
                findings.append(Finding("TYPO3-003", "HIGH", "Missing or Weak TYPO3_ENCRYPTION_KEY",
                    f"Service '{svc_name}' lacks a 32+ char high-entropy TYPO3_ENCRYPTION_KEY.", ef, el,
                    "Generate a 96-hex TYPO3_ENCRYPTION_KEY or mount TYPO3_ENCRYPTION_KEY_FILE."))
        db_raw, df, dl = svc_env.get("TYPO3_DB_PASSWORD", svc_env.get("DB_PASSWORD", ("", cfile, line)))
        db_val = resolve_var_ref(db_raw, svc_env)
        if not has_valid_secret_file(svc_env, "TYPO3_DB_PASSWORD_FILE"):
            if not db_val or is_weak_secret(db_val, min_len=16):
                findings.append(Finding("TYPO3-004", "HIGH", "Weak or Unset TYPO3 DB Password",
                    f"Service '{svc_name}' has weak/unset TYPO3_DB_PASSWORD.", df, dl,
                    "Set a >=16-char high-entropy TYPO3_DB_PASSWORD or mount *_FILE."))
        for pe in svc.get("ports", []):
            pub = is_public_port(pe)
            if pub:
                findings.append(Finding("TYPO3-005", "MEDIUM", "TYPO3 Bound to Public Interface",
                    f"Service '{svc_name}' exposes port '{pub}' on 0.0.0.0.", cfile, pe.get("line", line),
                    "Bind to 127.0.0.1:<port>:<container_port> behind a reverse proxy."))
    return findings
