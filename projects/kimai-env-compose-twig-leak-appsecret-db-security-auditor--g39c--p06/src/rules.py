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

FIXED_VERSION = (2, 56, 0)
TARGET_KEYWORD = "kimai"

def _db_url_has_weak_pw(url: str) -> bool:
    u = url.strip()
    if not u:
        return True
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
            findings.append(Finding("KIMAI-001", "HIGH", "Unpinned Kimai Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.", cfile, line,
                "Pin to kimai/kimai2:2.56.0 or newer."))
        elif parsed is not None and semver_lt(parsed, FIXED_VERSION):
            findings.append(Finding("KIMAI-002", "CRITICAL", "Vulnerable Kimai Version (CVE-2026-80198)",
                f"Service '{svc_name}' runs Kimai {tag} (< 2.56.0), vulnerable to Twig secret exfiltration.", cfile, line,
                "Upgrade Kimai image to >= 2.56.0."))
        sec_raw, sf, sl = svc_env.get("APP_SECRET", ("", cfile, line))
        sec_val = resolve_var_ref(sec_raw, svc_env)
        if not has_valid_secret_file(svc_env, "APP_SECRET_FILE"):
            if not sec_val or is_weak_secret(sec_val, min_len=32):
                findings.append(Finding("KIMAI-003", "HIGH", "Missing or Weak Kimai APP_SECRET",
                    f"Service '{svc_name}' has weak/unset APP_SECRET.", sf, sl,
                    "Set a 32+ char high-entropy APP_SECRET or mount APP_SECRET_FILE."))
        db_raw, df, dl = svc_env.get("DATABASE_URL", ("", cfile, line))
        db_val = resolve_var_ref(db_raw, svc_env)
        if not has_valid_secret_file(svc_env, "DATABASE_URL_FILE"):
            if _db_url_has_weak_pw(db_val):
                findings.append(Finding("KIMAI-004", "HIGH", "Weak, Empty, or Missing Kimai DATABASE_URL Password",
                    f"Service '{svc_name}' has weak/empty/missing credentials in DATABASE_URL.", df, dl,
                    "Use a >=16-char high-entropy password in DATABASE_URL or mount DATABASE_URL_FILE."))
        for pe in svc.get("ports", []):
            pub = is_public_port(pe)
            if pub:
                findings.append(Finding("KIMAI-005", "MEDIUM", "Kimai Bound to Public Interface",
                    f"Service '{svc_name}' exposes port '{pub}' on 0.0.0.0.", cfile, pe.get("line", line),
                    "Bind to 127.0.0.1:<port>:<container_port> behind a reverse proxy."))
    return findings
