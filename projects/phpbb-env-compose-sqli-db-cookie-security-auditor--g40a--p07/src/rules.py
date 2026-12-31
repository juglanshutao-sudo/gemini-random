from pathlib import Path
from typing import Any, Dict, List
try:
    from src.engine import (
    parse_env_file, parse_compose_file, resolve_var_ref, has_valid_secret_file,
    is_target_service, extract_version_tag, parse_semver_tuple, is_public_port_binding, is_weak_secret,
    )
except ImportError:
    from engine import (
        parse_env_file, parse_compose_file, resolve_var_ref, has_valid_secret_file,
        is_target_service, extract_version_tag, parse_semver_tuple, is_public_port_binding, is_weak_secret,
    )

KEYWORDS = ("phpbb",)


def audit_directory(target_dir) -> List[Dict[str, Any]]:
    target_dir = Path(target_dir)
    findings: List[Dict[str, Any]] = []
    base_env = parse_env_file(target_dir / ".env")
    compose_path = target_dir / "docker-compose.yml"
    services = parse_compose_file(compose_path)
    rel_compose = "docker-compose.yml"

    for svc_name, svc in services.items():
        img_raw = resolve_var_ref(svc.get("image") or "", base_env)
        if not is_target_service(svc_name, img_raw, KEYWORDS):
            continue
        svc_env = dict(base_env)
        for ef in svc.get("env_file", []):
            svc_env.update(parse_env_file(target_dir / ef))
        svc_env.update(svc.get("environment", {}))

        tag, is_unpinned, is_digest = extract_version_tag(img_raw)
        if img_raw and is_unpinned:
            findings.append({"rule_id": "PHPBB-001", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' uses unpinned phpBB image '{img_raw}'."})
        elif img_raw and not is_digest:
            ver, is_pre = parse_semver_tuple(tag)
            if ver is not None and (ver < (3, 3, 11) or (ver == (3, 3, 11) and is_pre)):
                findings.append({"rule_id": "PHPBB-002", "severity": "CRITICAL", "file": rel_compose,
                                 "message": f"Service '{svc_name}' runs phpBB {tag} (< 3.3.11, vulnerable to CVE-2026-48613 SQL injection)."})

        db_type = resolve_var_ref(
            svc_env.get("PHPBB_DATABASE_TYPE", svc_env.get("DB_DRIVER", svc_env.get("DB_TYPE", ""))), base_env
        ).strip().lower()
        db_host = resolve_var_ref(svc_env.get("PHPBB_DATABASE_HOST", svc_env.get("DB_HOST", "")), base_env).strip()
        db_pw = next((svc_env[k] for k in ("PHPBB_DATABASE_PASSWORD", "DB_PASSWORD", "MYSQL_PASSWORD", "MARIADB_PASSWORD") if k in svc_env), None)
        is_pure_sqlite = ("sqlite" in db_type) and not db_host and (db_pw is None)
        if not is_pure_sqlite:
            db_file_ok = has_valid_secret_file(
                svc_env, ["PHPBB_DATABASE_PASSWORD_FILE", "DB_PASSWORD_FILE", "MYSQL_PASSWORD_FILE", "MARIADB_PASSWORD_FILE"], base_env
            )
            if not db_file_ok and is_weak_secret(db_pw, base_env):
                findings.append({"rule_id": "PHPBB-003", "severity": "HIGH", "file": rel_compose,
                                 "message": f"Service '{svc_name}' has weak/unset PHPBB_DATABASE_PASSWORD."})

        cookie_sec = resolve_var_ref(svc_env.get("PHPBB_COOKIE_SECURE", ""), base_env).strip().lower()
        if cookie_sec not in ("1", "true", "yes", "on"):
            findings.append({"rule_id": "PHPBB-004", "severity": "MEDIUM", "file": rel_compose,
                             "message": f"Service '{svc_name}' does not enforce PHPBB_COOKIE_SECURE=true."})

        if any(is_public_port_binding(p, base_env) for p in svc.get("ports", [])):
            findings.append({"rule_id": "PHPBB-005", "severity": "MEDIUM", "file": rel_compose,
                             "message": f"Service '{svc_name}' exposes phpBB port publicly (bind to 127.0.0.1 behind TLS reverse proxy)."})
    return findings
