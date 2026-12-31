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

KEYWORDS = ("piwigo",)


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
            findings.append({"rule_id": "PIWIGO-001", "severity": "HIGH", "file": rel,
                             "message": f"Service '{svc_name}' uses unpinned Piwigo image '{img_raw}'."})
        elif img_raw and not is_digest:
            ver, is_pre = parse_semver_tuple(tag)
            if ver is not None and (ver < (16, 4, 0) or (ver == (16, 4, 0) and is_pre)):
                findings.append({"rule_id": "PIWIGO-002", "severity": "CRITICAL", "file": rel,
                                 "message": f"Service '{svc_name}' runs Piwigo {tag} (< 16.4.0, vulnerable to CVE-2026-42322 RCE / CVE-2026-42323 SQLi)."})

        db_file_ok = has_valid_secret_file(
            svc_env, ["PIWIGO_DB_PASSWORD_FILE", "MYSQL_PASSWORD_FILE", "DB_PASSWORD_FILE", "MARIADB_PASSWORD_FILE"], base_env
        )
        db_pw = next((svc_env[k] for k in ("PIWIGO_DB_PASSWORD", "MYSQL_PASSWORD", "DB_PASSWORD", "MARIADB_PASSWORD") if k in svc_env), None)
        if not db_file_ok and is_weak_secret(db_pw, base_env):
            findings.append({"rule_id": "PIWIGO-003", "severity": "HIGH", "file": rel,
                             "message": f"Service '{svc_name}' has weak/unset Piwigo database password."})

        puid = resolve_var_ref(svc_env.get("PUID", ""), base_env).strip()
        if puid == "0":
            findings.append({"rule_id": "PIWIGO-004", "severity": "HIGH", "file": rel,
                             "message": f"Service '{svc_name}' runs Piwigo container with PUID=0 (root)."})

        if any(is_public_port_binding(p, base_env) for p in svc.get("ports", [])):
            findings.append({"rule_id": "PIWIGO-005", "severity": "MEDIUM", "file": rel,
                             "message": f"Service '{svc_name}' exposes Piwigo port publicly (bind to 127.0.0.1 behind TLS reverse proxy)."})
    return findings
