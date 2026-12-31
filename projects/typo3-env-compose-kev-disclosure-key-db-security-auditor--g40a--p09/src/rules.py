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

KEYWORDS = ("typo3",)


def _is_vulnerable_typo3(ver, is_pre):
    if ver is None:
        return False
    major = ver[0]
    if major < 13:
        return True
    if major == 13:
        return ver < (13, 4, 40) or (ver == (13, 4, 40) and is_pre)
    if major == 14:
        return ver < (14, 3, 12) or (ver == (14, 3, 12) and is_pre)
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
            findings.append({"rule_id": "TYPO3-001", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' uses unpinned TYPO3 image '{img_raw}'."})
        elif img_raw and not is_digest:
            ver, is_pre = parse_semver_tuple(tag)
            if _is_vulnerable_typo3(ver, is_pre):
                findings.append({"rule_id": "TYPO3-002", "severity": "CRITICAL", "file": rel_compose,
                                 "message": f"Service '{svc_name}' runs TYPO3 {tag} (vulnerable to CISA KEV CVE-2026-125160; upgrade to 13.4.40+ or 14.3.12+)."})

        enc_file_ok = has_valid_secret_file(svc_env, ["TYPO3_ENCRYPTION_KEY_FILE", "TYPO3__SYS__encryptionKey_FILE"], base_env)
        enc_key = svc_env.get("TYPO3_ENCRYPTION_KEY", svc_env.get("TYPO3__SYS__encryptionKey"))
        if not enc_file_ok and is_weak_secret(enc_key, base_env):
            findings.append({"rule_id": "TYPO3-003", "severity": "HIGH", "file": rel_compose,
                             "message": f"Service '{svc_name}' has weak/unset TYPO3_ENCRYPTION_KEY."})

        db_driver = resolve_var_ref(
            svc_env.get("TYPO3_DB_DRIVER", svc_env.get("TYPO3__DB__Connections__Default__driver", "")), base_env
        ).strip().lower()
        db_host = resolve_var_ref(
            svc_env.get("TYPO3_DB_HOST", svc_env.get("TYPO3__DB__Connections__Default__host", "")), base_env
        ).strip()
        is_pure_sqlite = ("sqlite" in db_driver) and not db_host
        if not is_pure_sqlite:
            db_file_ok = has_valid_secret_file(
                svc_env, ["TYPO3_DB_PASSWORD_FILE", "DB_PASSWORD_FILE", "TYPO3__DB__Connections__Default__password_FILE"], base_env
            )
            db_pw = next((svc_env[k] for k in ("TYPO3_DB_PASSWORD", "TYPO3_DB_PASS", "TYPO3__DB__Connections__Default__password", "DB_PASSWORD") if k in svc_env), None)
            if not db_file_ok and is_weak_secret(db_pw, base_env):
                findings.append({"rule_id": "TYPO3-004", "severity": "HIGH", "file": rel_compose,
                                 "message": f"Service '{svc_name}' has weak/unset TYPO3_DB_PASSWORD."})

        if any(is_public_port_binding(p, base_env) for p in svc.get("ports", [])):
            findings.append({"rule_id": "TYPO3-005", "severity": "MEDIUM", "file": rel_compose,
                             "message": f"Service '{svc_name}' exposes TYPO3 port publicly (bind to 127.0.0.1 behind TLS reverse proxy)."})
    return findings
