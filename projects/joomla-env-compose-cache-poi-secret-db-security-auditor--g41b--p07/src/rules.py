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

KEYWORDS = ("joomla",)


def _is_vuln_joomla(ver: tuple[int, int, int], is_pre: bool) -> bool:
    major = ver[0]
    if major < 5:
        return True
    if major == 5:
        return ver < (5, 4, 12) or (ver == (5, 4, 12) and is_pre)
    if major == 6:
        return ver < (6, 2, 2) or (ver == (6, 2, 2) and is_pre)
    return False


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
            if not tag or tag.lower() in ("latest", "stable", "apache", "fpm") or (ver is None and not has_digest):
                findings.append({"rule_id": "JOOMLA-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Unpinned or runtime-only Joomla image tag '{img}'; pin to >= 5.4.12 or >= 6.2.2 (CVE-2026-133347)."})
            elif ver is not None and _is_vuln_joomla(ver, is_pre):
                findings.append({"rule_id": "JOOMLA-002", "severity": "CRITICAL", "service": svc_name, "file": compose_name, "message": f"Joomla {tag} is vulnerable to CVE-2026-133347 (file-cache PHP Object Injection); upgrade to >= 5.4.12 or >= 6.2.2."})

            db_pw = env.get("JOOMLA_DB_PASSWORD") or env.get("MYSQL_PASSWORD") or ""
            if not any(env.get(k) for k in ("JOOMLA_DB_PASSWORD_FILE", "MYSQL_PASSWORD_FILE")) and is_weak_secret(db_pw):
                findings.append({"rule_id": "JOOMLA-003", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing Joomla database password."})

            if env.get("JOOMLA_CACHE_HANDLER", "").strip().lower() == "file":
                findings.append({"rule_id": "JOOMLA-006", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Joomla file cache handler enabled (direct attack surface for CVE-2026-133347); prefer redis/apcu/memcached."})

            if env.get("JOOMLA_DEBUG", "").lower() in ("1", "true"):
                findings.append({"rule_id": "JOOMLA-007", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": "JOOMLA_DEBUG is enabled in production."})

            j_sec = env.get("JOOMLA_SECRET") or ""
            if j_sec and is_weak_secret(j_sec):
                findings.append({"rule_id": "JOOMLA-004", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak JOOMLA_SECRET value."})
            if env.get("JOOMLA_DB_USER", "").lower() == "root":
                findings.append({"rule_id": "JOOMLA-008", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": "Joomla connects to database as root user; use least-privilege DB user."})

            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "JOOMLA-005", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Public port binding exposed on 0.0.0.0: {p}"})

        elif is_db_service(svc_name, img):
            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "JOOMLA-DB-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Database port publicly exposed on 0.0.0.0: {p}"})
            for k in ("MYSQL_ROOT_PASSWORD", "MARIADB_ROOT_PASSWORD", "POSTGRES_PASSWORD"):
                if k in env and is_weak_secret(env.get(k, "")):
                    findings.append({"rule_id": "JOOMLA-DB-002", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Weak database root/admin password in {k}"})
    return findings
