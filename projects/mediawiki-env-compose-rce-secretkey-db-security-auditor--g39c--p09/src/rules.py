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

TARGET_KEYWORD = "mediawiki"
BRANCH_FIXES = {
    (1, 43): (1, 43, 14),
    (1, 45): (1, 45, 9),
    (1, 46): (1, 46, 5),
    (1, 47): (1, 47, 1),
}

def _is_mw_vulnerable(parsed):
    maj, mino, pat, is_pre = parsed
    if (maj, mino) < (1, 43) or (maj, mino) == (1, 44):
        return True
    if (maj, mino) in BRANCH_FIXES:
        return semver_lt(parsed, BRANCH_FIXES[(maj, mino)])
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
            findings.append(Finding("MW-001", "HIGH", "Unpinned MediaWiki Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.", cfile, line,
                "Pin to a patched MediaWiki release (1.43.14 / 1.45.9 / 1.46.5 / 1.47.1+)."))
        elif parsed is not None and _is_mw_vulnerable(parsed):
            findings.append(Finding("MW-002", "CRITICAL", "Vulnerable MediaWiki Version (CVE-2026-151292)",
                f"Service '{svc_name}' runs MediaWiki {tag}, vulnerable to Action API output injection.", cfile, line,
                "Upgrade MediaWiki to 1.43.14 / 1.45.9 / 1.46.5 / 1.47.1 or newer."))
        sk_raw, sf, sl = svc_env.get("MW_SECRET_KEY", ("", cfile, line))
        sk_val = resolve_var_ref(sk_raw, svc_env)
        if not has_valid_secret_file(svc_env, "MW_SECRET_KEY_FILE"):
            if not sk_val or is_weak_secret(sk_val, min_len=32):
                findings.append(Finding("MW-003", "HIGH", "Missing or Weak MediaWiki MW_SECRET_KEY",
                    f"Service '{svc_name}' has weak/unset MW_SECRET_KEY.", sf, sl,
                    "Set a 64-hex / 32+ char high-entropy MW_SECRET_KEY or mount MW_SECRET_KEY_FILE."))
        db_type = resolve_var_ref(svc_env.get("MEDIAWIKI_DB_TYPE", ("", "", 0))[0], svc_env).strip().lower()
        if db_type not in ("sqlite", "sqlite3") and not has_valid_secret_file(svc_env, "MEDIAWIKI_DB_PASSWORD_FILE"):
            db_raw, df, dl = svc_env.get("MEDIAWIKI_DB_PASSWORD", ("", cfile, line))
            db_val = resolve_var_ref(db_raw, svc_env)
            if not db_val or is_weak_secret(db_val, min_len=16):
                findings.append(Finding("MW-004", "HIGH", "Weak or Unset MediaWiki DB Password",
                    f"Service '{svc_name}' has weak/unset MEDIAWIKI_DB_PASSWORD.", df, dl,
                    "Set a >=16-char high-entropy MEDIAWIKI_DB_PASSWORD or mount MEDIAWIKI_DB_PASSWORD_FILE."))
        for pe in svc.get("ports", []):
            pub = is_public_port(pe)
            if pub:
                findings.append(Finding("MW-005", "MEDIUM", "MediaWiki Bound to Public Interface",
                    f"Service '{svc_name}' exposes port '{pub}' on 0.0.0.0.", cfile, pe.get("line", line),
                    "Bind to 127.0.0.1:<port>:<container_port> behind a reverse proxy."))
    return findings
