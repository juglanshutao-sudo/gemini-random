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

KEYWORDS = ("mantisbt", "mantis")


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
            findings.append({"rule_id": "MANTIS-001", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' uses unpinned MantisBT image '{img_raw}'."})
        elif img_raw and not is_digest:
            ver, is_pre = parse_semver_tuple(tag)
            if ver is not None and (ver < (2, 28, 4) or (ver == (2, 28, 4) and is_pre)):
                findings.append({"rule_id": "MANTIS-002", "severity": "CRITICAL", "file": rel_compose,
                                 "message": f"Service '{svc_name}' runs MantisBT {tag} (< 2.28.4, vulnerable to CVE-2026-47156 SOAP API auth bypass)."})

        salt_file_ok = has_valid_secret_file(svc_env, ["MANTIS_CRYPTO_MASTER_SALT_FILE", "CRYPTO_MASTER_SALT_FILE"], base_env)
        salt_val = svc_env.get("MANTIS_CRYPTO_MASTER_SALT", svc_env.get("CRYPTO_MASTER_SALT"))
        if not salt_file_ok and is_weak_secret(salt_val, base_env):
            findings.append({"rule_id": "MANTIS-003", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' has weak/unset MANTIS_CRYPTO_MASTER_SALT."})

        db_file_ok = has_valid_secret_file(
            svc_env, ["MANTIS_DB_PASSWORD_FILE", "MYSQL_PASSWORD_FILE", "DB_PASSWORD_FILE", "MARIADB_PASSWORD_FILE"], base_env
        )
        db_pw = next((svc_env[k] for k in ("MANTIS_DB_PASSWORD", "MYSQL_PASSWORD", "DB_PASSWORD", "MARIADB_PASSWORD") if k in svc_env), None)
        if not db_file_ok and is_weak_secret(db_pw, base_env):
            findings.append({"rule_id": "MANTIS-004", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' has weak/unset database password."})

        if any(is_public_port_binding(p, base_env) for p in svc.get("ports", [])):
            findings.append({"rule_id": "MANTIS-005", "severity": "MEDIUM", "file": rel_compose,
                             "message": f"Service '{svc_name}' exposes MantisBT port publicly (bind to 127.0.0.1 behind TLS reverse proxy)."})
    return findings
