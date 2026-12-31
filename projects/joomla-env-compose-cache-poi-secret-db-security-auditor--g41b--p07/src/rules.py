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

KEYWORDS = ("joomla",)


def _is_vuln_joomla(ver, is_pre):
    if ver is None:
        return False
    major = ver[0]
    if major < 5:
        return True
    if major == 5:
        return ver < (5, 4, 12) or (ver == (5, 4, 12) and is_pre)
    if major == 6:
        return ver < (6, 2, 2) or (ver == (6, 2, 2) and is_pre)
    return False


def audit_directory(target_dir) -> List[Dict[str, Any]]:
    target_dir = Path(target_dir)
    findings: List[Dict[str, Any]] = []
    base_env = parse_env_file(target_dir / ".env")
    services = parse_compose_file(target_dir / "docker-compose.yml")
    rel = "docker-compose.yml"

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
            findings.append({"rule_id": "JOOMLA-001", "severity": "HIGH", "file": rel,
                             "message": f"Service '{svc_name}' uses unpinned Joomla image '{img_raw}'."})
        elif img_raw and not is_digest:
            ver, is_pre = parse_semver_tuple(tag)
            if _is_vuln_joomla(ver, is_pre):
                findings.append({"rule_id": "JOOMLA-002", "severity": "CRITICAL", "file": rel,
                                 "message": f"Service '{svc_name}' runs Joomla {tag} (vulnerable to CVE-2026-133347 file-cache PHP object injection; upgrade to 5.4.12+ or 6.2.2+)."})

        db_file_ok = has_valid_secret_file(svc_env, ["JOOMLA_DB_PASSWORD_FILE", "MYSQL_PASSWORD_FILE", "DB_PASSWORD_FILE"], base_env)
        db_pw = next((svc_env[k] for k in ("JOOMLA_DB_PASSWORD", "MYSQL_PASSWORD", "DB_PASSWORD") if k in svc_env), None)
        if not db_file_ok and is_weak_secret(db_pw, base_env):
            findings.append({"rule_id": "JOOMLA-003", "severity": "HIGH", "file": rel,
                             "message": f"Service '{svc_name}' has weak/unset JOOMLA_DB_PASSWORD."})

        sec_file_ok = has_valid_secret_file(svc_env, ["JOOMLA_SECRET_FILE", "JOOMLA_ADMIN_PASSWORD_FILE"], base_env)
        sec_val = next((svc_env[k] for k in ("JOOMLA_SECRET", "JOOMLA_ADMIN_PASSWORD") if k in svc_env), None)
        if not sec_file_ok and is_weak_secret(sec_val, base_env):
            findings.append({"rule_id": "JOOMLA-004", "severity": "HIGH", "file": rel,
                             "message": f"Service '{svc_name}' has weak/unset JOOMLA_SECRET."})

        if any(is_public_port_binding(p, base_env) for p in svc.get("ports", [])):
            findings.append({"rule_id": "JOOMLA-005", "severity": "MEDIUM", "file": rel,
                             "message": f"Service '{svc_name}' exposes Joomla port publicly (bind to 127.0.0.1 behind TLS reverse proxy)."})
    return findings
