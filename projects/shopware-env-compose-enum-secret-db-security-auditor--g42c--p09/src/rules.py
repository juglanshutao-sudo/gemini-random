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

import re

KEYWORDS = ("shopware", "dockware")


def _parse_4part_ver(tag: str) -> tuple[tuple[int, int, int, int] | None, bool]:
    if not tag:
        return None, False
    tl = tag.lower().strip()
    m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?", tl)
    if not m:
        return None, False
    ver = (int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4) or 0))
    tail = tl[m.end() :]
    is_pre = bool(re.search(r"(?:^|[-._])(rc|alpha|beta|dev|pre)(?:\d+|$|[-._])", tail))
    return ver, is_pre


def _is_vuln_shopware(ver: tuple[int, int, int, int], is_pre: bool) -> bool:
    if ver[:2] < (6, 6):
        return True
    if ver[:2] == (6, 6):
        return ver < (6, 6, 10, 15) or (ver == (6, 6, 10, 15) and is_pre)
    if ver[:2] == (6, 7):
        return ver < (6, 7, 8, 1) or (ver == (6, 7, 8, 1) and is_pre)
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
            ver, is_pre = _parse_4part_ver(tag)
            if not tag or tag.lower() in ("latest", "stable", "dev") or (ver is None and not has_digest):
                findings.append({"rule_id": "SHOPWARE-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Unpinned Shopware image '{img}'; pin to >= 6.6.10.15 or >= 6.7.8.1 (CVE-2026-31888)."})
            elif ver is not None and _is_vuln_shopware(ver, is_pre):
                findings.append({"rule_id": "SHOPWARE-002", "severity": "CRITICAL", "service": svc_name, "file": compose_name, "message": f"Shopware {tag} is vulnerable to CVE-2026-31888 (Store API customer account enumeration); upgrade to >= 6.6.10.15 or >= 6.7.8.1."})

            app_sec = env.get("APP_SECRET") or ""
            if not env.get("APP_SECRET_FILE") and is_weak_secret(app_sec, min_len=24):
                findings.append({"rule_id": "SHOPWARE-003", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Weak or missing Shopware APP_SECRET."})

            if env.get("APP_ENV", "").lower() == "dev" or env.get("APP_DEBUG", "").lower() in ("1", "true"):
                findings.append({"rule_id": "SHOPWARE-004", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": "Shopware APP_ENV=dev or APP_DEBUG=1 enabled in production."})

            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "SHOPWARE-005", "severity": "MEDIUM", "service": svc_name, "file": compose_name, "message": f"Public port exposed on 0.0.0.0: {p}"})

        elif is_db_service(svc_name, img):
            for p in svc.get("ports", []):
                if is_public_port_binding(p):
                    findings.append({"rule_id": "SHOPWARE-DB-001", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Database port publicly exposed on 0.0.0.0: {p}"})
            for k in ("MYSQL_ROOT_PASSWORD", "MARIADB_ROOT_PASSWORD", "POSTGRES_PASSWORD"):
                if k in env and is_weak_secret(env.get(k, "")):
                    findings.append({"rule_id": "SHOPWARE-DB-002", "severity": "HIGH", "service": svc_name, "file": compose_name, "message": f"Weak database root/admin password in {k}"})
    return findings
