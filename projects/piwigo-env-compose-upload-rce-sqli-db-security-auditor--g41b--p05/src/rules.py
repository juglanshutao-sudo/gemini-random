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

FIXED_VERSION = (16, 4, 0)
KEYWORDS = ("piwigo",)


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
                findings.append({"rule_id": "PIWIGO-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Unpinned Piwigo image tag '{img}'; pin to >= 16.4.0 (CVE-2026-42322/42323)."})
            elif ver is not None and (ver < FIXED_VERSION or (ver == FIXED_VERSION and is_pre)):
                findings.append({"rule_id": "PIWIGO-002", "severity": "CRITICAL", "service": svc_name, "file": compose_name, "message": f"Piwigo {tag} is vulnerable to CVE-2026-42322 (upload RCE) and CVE-2026-42323 (SQLi); upgrade to >= 16.4.0."})

            db_pw = env.get("MYSQL_PASSWORD") or env.get("PIWIGO_DB_PASSWORD") or env.get("DB_PASSWORD") or ""
            if not any(env.get(k) for k in ("MYSQL_PASSWORD_FILE", "PIWIGO_DB_PASSWORD_FILE", "DB_PASSWORD_FILE")) and is_weak_secret(db_pw):
                findings.append({"rule_id": "PIWIGO-003", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing Piwigo database password."})

            if env.get("PUID", "").strip() == "0" or env.get("PGID", "").strip() == "0" or svc.get("user", "").startswith("0") or svc.get("privileged"):
                findings.append({"rule_id": "PIWIGO-004", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Piwigo container runs as root (PUID/PGID=0, user=0, or privileged=true); amplifies upload RCE blast radius."})

            if env.get("PIWIGO_DEBUG", "").lower() in ("1", "true") or env.get("DEBUG", "").lower() in ("1", "true"):
                findings.append({"rule_id": "PIWIGO-006", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": "Debug mode enabled on Piwigo deployment."})

            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "PIWIGO-005", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Public port binding exposed on 0.0.0.0: {p}"})

        elif is_db_service(svc_name, img):
            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "PIWIGO-DB-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Database port publicly exposed on 0.0.0.0: {p}"})
            for k in ("MYSQL_ROOT_PASSWORD", "MARIADB_ROOT_PASSWORD", "POSTGRES_PASSWORD"):
                if k in env and is_weak_secret(env.get(k, "")):
                    findings.append({"rule_id": "PIWIGO-DB-002", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Weak database root/admin password in {k}"})
    return findings
