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

KEYWORDS = ("suitecrm",)


def _is_vulnerable_suitecrm(ver, is_pre):
    if ver is None:
        return False
    major = ver[0]
    if major < 7:
        return True
    if major == 7:
        return ver < (7, 15, 2) or (ver == (7, 15, 2) and is_pre)
    if major == 8:
        return ver < (8, 10, 2) or (ver == (8, 10, 2) and is_pre)
    return False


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
            findings.append({"rule_id": "SCRM-001", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' uses unpinned SuiteCRM image '{img_raw}'."})
        elif img_raw and not is_digest:
            ver, is_pre = parse_semver_tuple(tag)
            if _is_vulnerable_suitecrm(ver, is_pre):
                findings.append({"rule_id": "SCRM-002", "severity": "CRITICAL", "file": rel_compose,
                                 "message": f"Service '{svc_name}' runs SuiteCRM {tag} (vulnerable to CVE-2026-63213 / CVE-2026-63215; upgrade to 7.15.2+ or 8.10.2+)."})

        app_file_ok = has_valid_secret_file(svc_env, ["APP_SECRET_FILE", "SUITECRM_APP_SECRET_FILE"], base_env)
        app_sec = svc_env.get("APP_SECRET", svc_env.get("SUITECRM_APP_SECRET"))
        if not app_file_ok and is_weak_secret(app_sec, base_env):
            findings.append({"rule_id": "SCRM-003", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' has weak/unset APP_SECRET."})

        db_file_ok = has_valid_secret_file(
            svc_env, ["SUITECRM_DATABASE_PASSWORD_FILE", "DB_PASSWORD_FILE", "MARIADB_PASSWORD_FILE"], base_env
        )
        db_pw = next((svc_env[k] for k in ("SUITECRM_DATABASE_PASSWORD", "DB_PASSWORD", "MARIADB_PASSWORD") if k in svc_env), None)
        if not db_file_ok and is_weak_secret(db_pw, base_env):
            findings.append({"rule_id": "SCRM-004", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' has weak/unset database password."})

        if any(is_public_port_binding(p, base_env) for p in svc.get("ports", [])):
            findings.append({"rule_id": "SCRM-005", "severity": "MEDIUM", "file": rel_compose,
                             "message": f"Service '{svc_name}' exposes SuiteCRM port publicly (bind to 127.0.0.1 behind TLS reverse proxy)."})
    return findings
