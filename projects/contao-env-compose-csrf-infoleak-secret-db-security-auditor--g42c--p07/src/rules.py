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

KEYWORDS = ("contao",)


def _is_vuln_contao(ver: tuple[int, int, int], is_pre: bool) -> bool:
    if ver[:2] < (5, 3):
        return True
    if ver[:2] == (5, 3):
        return ver < (5, 3, 50) or (ver == (5, 3, 50) and is_pre)
    if (5, 4) <= ver[:2] <= (5, 6):
        return True
    if ver[:2] == (5, 7):
        return ver < (5, 7, 12) or (ver == (5, 7, 12) and is_pre)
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
            if not tag or tag.lower() in ("latest", "stable", "edge") or (ver is None and not has_digest):
                findings.append({"rule_id": "CONTAO-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Unpinned Contao image '{img}'; pin to >= 5.3.50 or >= 5.7.12 (CVE-2026-107848)."})
            elif ver is not None and _is_vuln_contao(ver, is_pre):
                findings.append({"rule_id": "CONTAO-002", "severity": "CRITICAL", "service": svc_name, "file": compose_name, "message": f"Contao {tag} is vulnerable to CVE-2026-107848 (Backend CSRF) and CVE-2026-107842 (Info Disclosure); upgrade to >= 5.3.50 or >= 5.7.12."})

            app_sec = env.get("APP_SECRET") or ""
            if not env.get("APP_SECRET_FILE") and is_weak_secret(app_sec, min_len=24):
                findings.append({"rule_id": "CONTAO-003", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing Symfony/Contao APP_SECRET."})

            if env.get("APP_ENV", "").lower() == "dev" or env.get("APP_DEBUG", "").lower() in ("1", "true"):
                findings.append({"rule_id": "CONTAO-004", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Contao running with APP_ENV=dev or APP_DEBUG=1 in production."})

            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "CONTAO-005", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Public port exposed on 0.0.0.0: {p}"})

        elif is_db_service(svc_name, img):
            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "CONTAO-DB-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Database port publicly exposed on 0.0.0.0: {p}"})
            for k in ("MYSQL_ROOT_PASSWORD", "MARIADB_ROOT_PASSWORD", "POSTGRES_PASSWORD"):
                if k in env and is_weak_secret(env.get(k, "")):
                    findings.append({"rule_id": "CONTAO-DB-002", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Weak database root/admin password in {k}"})
    return findings
