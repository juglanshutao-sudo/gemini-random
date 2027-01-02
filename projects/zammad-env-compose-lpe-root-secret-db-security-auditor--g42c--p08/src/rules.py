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

FIXED_VERSION = (7, 2, 0)
KEYWORDS = ("zammad",)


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
            if not tag or tag.lower() in ("latest", "stable", "edge") or (ver is None and not has_digest):
                findings.append({"rule_id": "ZAMMAD-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Unpinned Zammad image '{img}'; pin to >= 7.2.0 (CVE-2026-102489/102490)."})
            elif ver is not None and (ver < FIXED_VERSION or (ver == FIXED_VERSION and is_pre)):
                findings.append({"rule_id": "ZAMMAD-002", "severity": "CRITICAL", "service": svc_name, "file": compose_name, "message": f"Zammad {tag} is below hardened 7.2.0 release (CVE-2026-102489 / CVE-2026-102490 LPE)."})

            db_pw = env.get("POSTGRESQL_PASS") or env.get("POSTGRES_PASSWORD") or ""
            if not any(env.get(k) for k in ("POSTGRESQL_PASS_FILE", "POSTGRES_PASSWORD_FILE")) and is_weak_secret(db_pw):
                findings.append({"rule_id": "ZAMMAD-003", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing Zammad PostgreSQL password."})

            if svc.get("user", "").startswith("0") or svc.get("privileged"):
                findings.append({"rule_id": "ZAMMAD-004", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Zammad container runs as root or privileged (amplifies CVE-2026-102490 LPE)."})

            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "ZAMMAD-005", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Public port exposed on 0.0.0.0: {p}"})

        elif is_db_service(svc_name, img):
            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "ZAMMAD-DB-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Database port publicly exposed on 0.0.0.0: {p}"})
            for k in ("MYSQL_ROOT_PASSWORD", "MARIADB_ROOT_PASSWORD", "POSTGRES_PASSWORD"):
                if k in env and is_weak_secret(env.get(k, "")):
                    findings.append({"rule_id": "ZAMMAD-DB-002", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Weak database root/admin password in {k}"})
    return findings
