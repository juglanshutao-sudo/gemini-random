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

KEYWORDS = ("humhub",)


def _is_vuln_humhub(ver: tuple[int, int, int], is_pre: bool) -> bool:
    if ver[:2] < (1, 18):
        return True
    if ver[:2] == (1, 18):
        return ver < (1, 18, 7) or (ver == (1, 18, 7) and is_pre)
    if ver[:2] == (1, 19):
        return ver < (1, 19, 1) or (ver == (1, 19, 1) and is_pre)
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
                findings.append({"rule_id": "HUMHUB-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Unpinned HumHub image '{img}'; pin to >= 1.18.7 or >= 1.19.1 (CVE-2026-115541)."})
            elif ver is not None and _is_vuln_humhub(ver, is_pre):
                findings.append({"rule_id": "HUMHUB-002", "severity": "CRITICAL", "service": svc_name, "file": compose_name, "message": f"HumHub {tag} is vulnerable to CVE-2026-115541 (Stored XSS) / CVE-2026-18526; upgrade to >= 1.18.7 or >= 1.19.1."})

            db_pw = env.get("HUMHUB_DB_PASSWORD") or env.get("MYSQL_PASSWORD") or env.get("DB_PASSWORD") or ""
            if not any(env.get(k) for k in ("HUMHUB_DB_PASSWORD_FILE", "MYSQL_PASSWORD_FILE")) and is_weak_secret(db_pw):
                findings.append({"rule_id": "HUMHUB-003", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing HumHub database password."})

            if env.get("HUMHUB_DEBUG", "").lower() in ("1", "true") or env.get("YII_DEBUG", "").lower() in ("1", "true"):
                findings.append({"rule_id": "HUMHUB-004", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": "HUMHUB_DEBUG / YII_DEBUG enabled in production."})

            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "HUMHUB-005", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Public port exposed on 0.0.0.0: {p}"})

        elif is_db_service(svc_name, img):
            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "HUMHUB-DB-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Database port publicly exposed on 0.0.0.0: {p}"})
            for k in ("MYSQL_ROOT_PASSWORD", "MARIADB_ROOT_PASSWORD", "POSTGRES_PASSWORD"):
                if k in env and is_weak_secret(env.get(k, "")):
                    findings.append({"rule_id": "HUMHUB-DB-002", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Weak database root/admin password in {k}"})
    return findings
