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

KEYWORDS = ("osticket",)


def _is_vuln_osticket(ver: tuple[int, int, int], is_pre: bool) -> bool:
    if ver[:2] < (1, 17):
        return True
    if ver[:2] == (1, 17):
        return ver < (1, 17, 8) or (ver == (1, 17, 8) and is_pre)
    if ver[:2] == (1, 18):
        return ver < (1, 18, 4) or (ver == (1, 18, 4) and is_pre)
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
                findings.append({"rule_id": "OSTICKET-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Unpinned osTicket image tag '{img}'; pin to >= 1.17.8 or >= 1.18.4 (CVE-2026-18363)."})
            elif ver is not None and _is_vuln_osticket(ver, is_pre):
                findings.append({"rule_id": "OSTICKET-002", "severity": "CRITICAL", "service": svc_name, "file": compose_name, "message": f"osTicket {tag} is vulnerable to CVE-2026-18363 (password reset bypass); upgrade to >= 1.17.8 or >= 1.18.4."})

            install_sec = env.get("INSTALL_SECRET") or env.get("OSTICKET_SECRET") or ""
            if not any(env.get(k) for k in ("INSTALL_SECRET_FILE", "OSTICKET_SECRET_FILE")) and is_weak_secret(install_sec):
                findings.append({"rule_id": "OSTICKET-003", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing osTicket INSTALL_SECRET."})

            db_pw = env.get("MYSQL_PASSWORD") or env.get("DB_PASSWORD") or ""
            if not any(env.get(k) for k in ("MYSQL_PASSWORD_FILE", "DB_PASSWORD_FILE")) and is_weak_secret(db_pw):
                findings.append({"rule_id": "OSTICKET-004", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing osTicket database password."})

            if env.get("FORCE_HTTPS", "").strip().lower() in ("0", "false", "no"):
                findings.append({"rule_id": "OSTICKET-006", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "FORCE_HTTPS is disabled on osTicket."})

            url = (env.get("OSTICKET_URL") or "").strip().lower()
            if url.startswith("http://") and not url.startswith(("http://localhost", "http://127.0.0.1")):
                findings.append({"rule_id": "OSTICKET-007", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Plaintext HTTP OSTICKET_URL configured: {url}"})

            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "OSTICKET-005", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Public port binding exposed on 0.0.0.0: {p}"})

        elif is_db_service(svc_name, img):
            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "OSTICKET-DB-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Database port publicly exposed on 0.0.0.0: {p}"})
            for k in ("MYSQL_ROOT_PASSWORD", "MARIADB_ROOT_PASSWORD", "POSTGRES_PASSWORD"):
                if k in env and is_weak_secret(env.get(k, "")):
                    findings.append({"rule_id": "OSTICKET-DB-002", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Weak database root/admin password in {k}"})
    return findings
