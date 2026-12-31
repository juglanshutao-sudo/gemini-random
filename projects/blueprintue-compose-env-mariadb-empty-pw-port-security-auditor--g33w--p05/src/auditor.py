"""blueprintUE Self-Hosted Edition offline security auditor (CVE-2026-126812 / GHSA-2qmp-cjw7-vvxj)."""
from __future__ import annotations
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, compose_files_in, extract_compose_services,
    extract_service_env, extract_image_tag, parse_semver, is_weak_secret, is_port_public,
)


def _is_vuln_bue(image: str) -> bool:
    tag = extract_image_tag(image)
    if tag is None or tag in ("latest", "stable"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return True
    return (sv[0], sv[1], sv[2]) < (4, 3, 7)


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_map = parse_env_file(target / ".env")
    for extra in ("database.env", "app.env"):
        env_map.update(parse_env_file(target / extra))

    for db_env_name in ("database.env", ".env"):
        df = parse_env_file(target / db_env_name)
        if df.get("MYSQL_ALLOW_EMPTY_PASSWORD", ("", 0))[0].lower() in ("yes", "true", "1"):
            findings.append(Finding(
                "BUE-001", "critical",
                "MYSQL_ALLOW_EMPTY_PASSWORD=yes allows passwordless root DB access (CVE-2026-126812)",
                db_env_name, df["MYSQL_ALLOW_EMPTY_PASSWORD"][1],
                "MYSQL_ALLOW_EMPTY_PASSWORD=yes",
                "Remove MYSQL_ALLOW_EMPTY_PASSWORD and set strong MYSQL_ROOT_PASSWORD & MYSQL_PASSWORD.",
                "CVE-2026-126812",
            ))

    for cpath in compose_files_in(target):
        svcs, lmap = extract_compose_services(cpath)
        cname = cpath.name
        for sname, svc in svcs.items():
            if not isinstance(svc, dict):
                continue
            image = str(svc.get("image", ""))
            s_env = extract_service_env(svc, env_map)
            line = lmap.get(f"{sname}.image", lmap.get(sname, 1))
            if "blueprintue" in image.lower() or "blueprintue" in sname.lower():
                if image and _is_vuln_bue(image):
                    findings.append(Finding(
                        "BUE-002", "critical",
                        "Vulnerable or unpinned blueprintUE Self-Hosted image (< 4.3.7, CVE-2026-126812)",
                        cname, line, f"image={image}",
                        "Upgrade blueprintUE Self-Hosted Edition to >= 4.3.7 and pin an explicit tag.",
                        "CVE-2026-126812",
                    ))
                if s_env.get("APP_DEBUG", "").lower() in ("true", "1", "yes"):
                    findings.append(Finding(
                        "BUE-005", "high", "blueprintUE APP_DEBUG enabled in production",
                        cname, lmap.get(f"{sname}.environment", line), "APP_DEBUG=true",
                        "Set APP_DEBUG=false in production.",
                    ))
            if any(k in image.lower() for k in ("mariadb", "mysql")) or sname.lower() in ("db", "database", "mariadb", "mysql"):
                if s_env.get("MYSQL_ALLOW_EMPTY_PASSWORD", "").lower() in ("yes", "true", "1") or s_env.get("MARIADB_ALLOW_EMPTY_ROOT_PASSWORD", "").lower() in ("yes", "true", "1"):
                    findings.append(Finding(
                        "BUE-001", "critical",
                        "MariaDB/MySQL empty root password enabled in Compose (CVE-2026-126812)",
                        cname, lmap.get(f"{sname}.environment", line), "MYSQL_ALLOW_EMPTY_PASSWORD=yes",
                        "Disable empty password and set a strong random root password.",
                        "CVE-2026-126812",
                    ))
                for p in (svc.get("ports") or []):
                    if is_port_public(p, env_map) and "3306" in str(p):
                        findings.append(Finding(
                            "BUE-003", "critical",
                            "MariaDB/MySQL port 3306 exposed publicly on 0.0.0.0 (CVE-2026-126812)",
                            cname, lmap.get(f"{sname}.ports", line), f"port={p}",
                            "Remove public 3306 port mapping or bind strictly to 127.0.0.1.",
                            "CVE-2026-126812",
                        ))
                if "MYSQL_ROOT_PASSWORD_FILE" not in s_env and "MARIADB_ROOT_PASSWORD_FILE" not in s_env:
                    pw = s_env.get("MYSQL_ROOT_PASSWORD") or s_env.get("MARIADB_ROOT_PASSWORD", "")
                    if is_weak_secret(pw, min_len=14):
                        findings.append(Finding(
                            "BUE-004", "high", "Weak or missing MariaDB/MySQL root password",
                            cname, lmap.get(f"{sname}.environment", line), "MYSQL_ROOT_PASSWORD weak/missing",
                            "Set a 16+ char random MYSQL_ROOT_PASSWORD or *_FILE secret.",
                        ))
    return findings
