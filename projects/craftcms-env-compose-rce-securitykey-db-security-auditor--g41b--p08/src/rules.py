from pathlib import Path
try:
    from src.engine import (
        find_compose_file,
        is_db_service,
        is_public_port_binding,
        is_target_service,
        is_weak_secret,
        load_service_env,
        parse_compose_file,
        parse_env_file,
        parse_image_ref,
        parse_semver_tuple,
        resolve_compose_vars,
    )
except ImportError:
    from engine import (
        find_compose_file,
        is_db_service,
        is_public_port_binding,
        is_target_service,
        is_weak_secret,
        load_service_env,
        parse_compose_file,
        parse_env_file,
        parse_image_ref,
        parse_semver_tuple,
        resolve_compose_vars,
    )

FIXED_VERSION = (5, 9, 14)
KEYWORDS = ("craftcms", "craft-cms", "craftcms/cms")


def audit_directory(target_dir: str | Path) -> list[dict]:
    target_dir = Path(target_dir)
    findings: list[dict] = []
    base_env = parse_env_file(target_dir / ".env")
    compose_path = find_compose_file(target_dir)
    compose_name = compose_path.name if compose_path else "docker-compose.yml"
    services = parse_compose_file(compose_path) if compose_path else {}

    for svc_name, svc in services.items():
        env = load_service_env(target_dir, svc, base_env)
        img = resolve_compose_vars(svc.get("image", ""), env)
        if is_target_service(svc_name, img, KEYWORDS):
            _, tag, has_digest = parse_image_ref(img)
            ver, is_pre = parse_semver_tuple(tag)
            if not tag or tag.lower() in ("latest", "stable", "edge", "main", "master") or (ver is None and not has_digest):
                findings.append({"rule_id": "CRAFT-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Unpinned Craft CMS image tag '{img}'; pin to >= 5.9.14 (CVE-2026-56382)."})
            elif ver is not None and (ver < FIXED_VERSION or (ver == FIXED_VERSION and is_pre)):
                findings.append({"rule_id": "CRAFT-002", "severity": "CRITICAL", "service": svc_name, "file": compose_name, "message": f"Craft CMS {tag} is vulnerable to CVE-2026-56382 (Yii2 event handler RCE); upgrade to >= 5.9.14."})

            sec_key = env.get("CRAFT_SECURITY_KEY") or env.get("SECURITY_KEY") or ""
            if not env.get("CRAFT_SECURITY_KEY_FILE") and is_weak_secret(sec_key, min_len=32):
                findings.append({"rule_id": "CRAFT-003", "severity": "CRITICAL", "service": svc_name, "file": compose_name, "message": "Weak or short (<32 chars) CRAFT_SECURITY_KEY."})

            db_pw = env.get("CRAFT_DB_PASSWORD") or env.get("DB_PASSWORD") or env.get("POSTGRES_PASSWORD") or ""
            if not any(env.get(k) for k in ("CRAFT_DB_PASSWORD_FILE", "DB_PASSWORD_FILE", "POSTGRES_PASSWORD_FILE")) and is_weak_secret(db_pw):
                findings.append({"rule_id": "CRAFT-004", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing Craft CMS database password."})

            if (env.get("CRAFT_ALLOW_ADMIN_CHANGES") or env.get("ALLOW_ADMIN_CHANGES") or "").lower() in ("1", "true"):
                findings.append({"rule_id": "CRAFT-006", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "CRAFT_ALLOW_ADMIN_CHANGES is enabled in production."})

            if (env.get("CRAFT_DEV_MODE") or env.get("DEV_MODE") or "").lower() in ("1", "true"):
                findings.append({"rule_id": "CRAFT-007", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": "CRAFT_DEV_MODE is enabled in production."})

            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "CRAFT-005", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Public port binding exposed on 0.0.0.0: {p}"})

        elif is_db_service(svc_name, img):
            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "CRAFT-DB-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Database port publicly exposed on 0.0.0.0: {p}"})
            for k in ("MYSQL_ROOT_PASSWORD", "MARIADB_ROOT_PASSWORD", "POSTGRES_PASSWORD"):
                if k in env and is_weak_secret(env.get(k, "")):
                    findings.append({"rule_id": "CRAFT-DB-002", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Weak database root/admin password in {k}"})
    return findings
