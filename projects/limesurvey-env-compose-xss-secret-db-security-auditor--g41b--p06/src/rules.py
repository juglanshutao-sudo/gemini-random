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

FIXED_VERSION = (7, 15, 1)
KEYWORDS = ("limesurvey",)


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
                findings.append({"rule_id": "LIME-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Unpinned LimeSurvey image tag '{img}'; pin to >= 7.15.1 (CVE-2026-146651)."})
            elif ver is not None and (ver < FIXED_VERSION or (ver == FIXED_VERSION and is_pre)):
                findings.append({"rule_id": "LIME-002", "severity": "CRITICAL", "service": svc_name, "file": compose_name, "message": f"LimeSurvey {tag} is vulnerable to CVE-2026-146651 (Stored XSS); upgrade to >= 7.15.1."})

            admin_pw = env.get("ADMIN_PASSWORD") or env.get("ADMIN_PASS") or env.get("LIMESURVEY_ADMIN_PASSWORD") or env.get("LIMESURVEY_ADMIN_PASS") or ""
            if not any(env.get(k) for k in ("ADMIN_PASSWORD_FILE", "LIMESURVEY_ADMIN_PASSWORD_FILE")) and is_weak_secret(admin_pw):
                findings.append({"rule_id": "LIME-003", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing LimeSurvey admin password."})

            db_pw = env.get("DB_PASSWORD") or env.get("LIMESURVEY_DB_PASSWORD") or env.get("MYSQL_PASSWORD") or ""
            if not any(env.get(k) for k in ("DB_PASSWORD_FILE", "LIMESURVEY_DB_PASSWORD_FILE", "MYSQL_PASSWORD_FILE")) and is_weak_secret(db_pw):
                findings.append({"rule_id": "LIME-004", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing LimeSurvey database password."})

            if any(env.get(k, "").lower() in ("1", "2", "true") for k in ("DEBUG", "LIMESURVEY_DEBUG", "YII_DEBUG")):
                findings.append({"rule_id": "LIME-006", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": "LimeSurvey/Yii debug mode enabled in production."})

            pub_url = (env.get("PUBLIC_URL") or env.get("BASE_URL") or "").strip().lower()
            if pub_url.startswith("http://") and not pub_url.startswith(("http://localhost", "http://127.0.0.1")):
                findings.append({"rule_id": "LIME-007", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Plaintext HTTP PUBLIC_URL/BASE_URL configured: {pub_url}"})

            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "LIME-005", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Public port binding exposed on 0.0.0.0: {p}"})

        elif is_db_service(svc_name, img):
            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "LIME-DB-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Database port publicly exposed on 0.0.0.0: {p}"})
            for k in ("MYSQL_ROOT_PASSWORD", "MARIADB_ROOT_PASSWORD", "POSTGRES_PASSWORD"):
                if k in env and is_weak_secret(env.get(k, "")):
                    findings.append({"rule_id": "LIME-DB-002", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Weak database root/admin password in {k}"})
    return findings
