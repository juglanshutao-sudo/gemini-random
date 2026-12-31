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

KEYWORDS = ("espocrm", "espo")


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
            findings.append({"rule_id": "ESPO-001", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' uses unpinned EspoCRM image '{img_raw}'."})
        elif img_raw and not is_digest:
            ver, is_pre = parse_semver_tuple(tag)
            if ver is not None and (ver < (9, 3, 9) or (ver == (9, 3, 9) and is_pre)):
                findings.append({"rule_id": "ESPO-002", "severity": "CRITICAL", "file": rel_compose,
                                 "message": f"Service '{svc_name}' runs EspoCRM {tag} (< 9.3.9, vulnerable to CVE-2026-53575 CSP nonce Stored XSS)."})

        # Check all configured secret keys without short-circuit masking
        secret_file_ok = has_valid_secret_file(
            svc_env, ["ESPOCRM_CRYPT_KEY_FILE", "ESPOCRM_CONFIG_CRYPT_KEY_FILE", "ESPOCRM_CONFIG_PASSWORD_SALT_FILE"], base_env
        )
        present_secrets = [k for k in ("ESPOCRM_CRYPT_KEY", "ESPOCRM_CONFIG_CRYPT_KEY", "ESPOCRM_CONFIG_PASSWORD_SALT") if k in svc_env]
        weak_any = any(is_weak_secret(svc_env[k], base_env) for k in present_secrets)
        if (not present_secrets and not secret_file_ok) or weak_any:
            findings.append({"rule_id": "ESPO-003", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' has weak/unset ESPOCRM_CRYPT_KEY or password salt."})

        db_file_ok = has_valid_secret_file(
            svc_env, ["ESPOCRM_DATABASE_PASSWORD_FILE", "ESPOCRM_CONFIG_DATABASE_PASSWORD_FILE", "DB_PASSWORD_FILE", "MARIADB_PASSWORD_FILE"], base_env
        )
        db_pw = next((svc_env[k] for k in ("ESPOCRM_DATABASE_PASSWORD", "ESPOCRM_CONFIG_DATABASE_PASSWORD", "DB_PASSWORD", "MARIADB_PASSWORD") if k in svc_env), None)
        if not db_file_ok and is_weak_secret(db_pw, base_env):
            findings.append({"rule_id": "ESPO-004", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' has weak/unset EspoCRM database password."})

        if any(is_public_port_binding(p, base_env) for p in svc.get("ports", [])):
            findings.append({"rule_id": "ESPO-005", "severity": "MEDIUM", "file": rel_compose,
                             "message": f"Service '{svc_name}' exposes EspoCRM port publicly (bind to 127.0.0.1 behind TLS reverse proxy)."})
    return findings
