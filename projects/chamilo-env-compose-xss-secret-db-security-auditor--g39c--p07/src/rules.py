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

FIXED_VERSION = (2, 0, 3)
TARGET_KEYWORD = "chamilo"

def _db_url_has_weak_pw(url: str) -> bool:
    u = url.strip()
    if u.lower().startswith("sqlite:"):
        return False
    if re.search(r"\$\{[^}]+\}", u):
        return True
    m = re.match(r"^[a-z0-9+.-]+://([^/@]+)@", u, re.I)
    if not m:
        return True
    userinfo = m.group(1)
    if ":" not in userinfo:
        return True
    raw_pw = userinfo.split(":", 1)[1]
    if not raw_pw:
        return True
    return is_weak_secret(unquote(raw_pw), min_len=16)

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
            findings.append(Finding("CHAM-001", "HIGH", "Unpinned Chamilo Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.", cfile, line,
                "Pin to chamilo/chamilo:2.0.3 or newer."))
        elif parsed is not None and semver_lt(parsed, FIXED_VERSION):
            findings.append(Finding("CHAM-002", "HIGH", "Vulnerable Chamilo Version (CVE-2026-54747)",
                f"Service '{svc_name}' runs Chamilo {tag} (< 2.0.3), vulnerable to stored XSS.", cfile, line,
                "Upgrade Chamilo image to >= 2.0.3."))
        sec_raw, sf, sl = svc_env.get("APP_SECRET", ("", cfile, line))
        sec_val = resolve_var_ref(sec_raw, svc_env)
        if not has_valid_secret_file(svc_env, "APP_SECRET_FILE"):
            if not sec_val or is_weak_secret(sec_val, min_len=32):
                findings.append(Finding("CHAM-003", "HIGH", "Missing or Weak Chamilo APP_SECRET",
                    f"Service '{svc_name}' has weak/unset APP_SECRET.", sf, sl,
                    "Set a 32+ char high-entropy APP_SECRET or mount APP_SECRET_FILE."))
        dbg_raw, df, dl = svc_env.get("APP_DEBUG", ("0", cfile, line))
        dbg_val = resolve_var_ref(dbg_raw, svc_env).strip().lower()
        env_raw, ef, el = svc_env.get("APP_ENV", ("prod", cfile, line))
        env_val = resolve_var_ref(env_raw, svc_env).strip().lower()
        if dbg_val in ("1", "true", "yes", "on") or env_val in ("dev", "development", "debug", "test"):
            findings.append(Finding("CHAM-004", "MEDIUM", "Chamilo Debug or Non-Production Mode Enabled",
                f"Service '{svc_name}' has APP_DEBUG='{dbg_val}' / APP_ENV='{env_val}'.",
                df if dbg_val in ("1", "true", "yes", "on") else ef,
                dl if dbg_val in ("1", "true", "yes", "on") else el,
                "Set APP_DEBUG=0 and APP_ENV=prod."))
        if not has_valid_secret_file(svc_env, "DB_PASSWORD_FILE") and not has_valid_secret_file(svc_env, "DATABASE_URL_FILE"):
            if "DATABASE_URL" in svc_env:
                du_raw, duf, dul = svc_env["DATABASE_URL"]
                if _db_url_has_weak_pw(resolve_var_ref(du_raw, svc_env)):
                    findings.append(Finding("CHAM-005", "HIGH", "Weak or Empty Chamilo DATABASE_URL Password",
                        f"Service '{svc_name}' has weak/empty credentials in DATABASE_URL.", duf, dul,
                        "Use a >=16-char high-entropy password in DATABASE_URL."))
            elif "DB_PASSWORD" in svc_env or "MYSQL_PASSWORD" in svc_env:
                key = "DB_PASSWORD" if "DB_PASSWORD" in svc_env else "MYSQL_PASSWORD"
                pw_raw, pwf, pwl = svc_env[key]
                pw_val = resolve_var_ref(pw_raw, svc_env)
                if not pw_val or is_weak_secret(pw_val, min_len=16):
                    findings.append(Finding("CHAM-005", "HIGH", f"Weak Chamilo {key}",
                        f"Service '{svc_name}' has weak/unset {key}.", pwf, pwl,
                        f"Set a >=16-char high-entropy {key} or mount DB_PASSWORD_FILE."))
        for pe in svc.get("ports", []):
            pub = is_public_port(pe)
            if pub:
                findings.append(Finding("CHAM-006", "MEDIUM", "Chamilo Bound to Public Interface",
                    f"Service '{svc_name}' exposes port '{pub}' on 0.0.0.0.", cfile, pe.get("line", line),
                    "Bind to 127.0.0.1:<port>:<container_port> behind a reverse proxy."))
    return findings
