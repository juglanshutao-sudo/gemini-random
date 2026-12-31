from pathlib import Path
from typing import List, Set
from .engine import (
    Finding,
    parse_env_file,
    find_compose_files,
    extract_compose_services,
    extract_service_env,
    extract_image_tag,
    parse_semver,
    semver_lt,
    parse_port_entry,
    has_host_network,
    is_weak_secret,
    is_truthy,
)

EMPTY_PW_KEYS = (
    "MYSQL_ALLOW_EMPTY_PASSWORD",
    "MYSQL_ALLOW_EMPTY_ROOT_PASSWORD",
    "MARIADB_ALLOW_EMPTY_PASSWORD",
    "MARIADB_ALLOW_EMPTY_ROOT_PASSWORD",
)


def _is_vuln_bue(image: str) -> bool:
    tag, is_digest = extract_image_tag(image)
    if is_digest and tag is None:
        return False
    if not tag or tag in ("latest", "main", "dev"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return False
    return semver_lt(sv, (4, 3, 7))


def audit_target(target_path: str) -> List[Finding]:
    target = Path(target_path)
    base_dir = target if target.is_dir() else target.parent
    findings: List[Finding] = []
    env_map = {}
    env_seen: Set[str] = set()

    for ename in (".env", "database.env", "app.env"):
        ef = base_dir / ename
        if ef.exists():
            e_data, e_lines = parse_env_file(ef)
            env_map.update(e_data)
            for k in EMPTY_PW_KEYS:
                if is_truthy(e_data.get(k)):
                    env_seen.add(k)
                    findings.append(Finding(
                        rule_id="BUE-001",
                        severity="critical",
                        title="MariaDB/MySQL empty root password enabled in env file",
                        file=str(ef),
                        line=e_lines.get(k, 1),
                        evidence=f"{k}={e_data.get(k)}",
                        remediation=f"Remove {k} and set strong MYSQL_ROOT_PASSWORD_FILE.",
                        cve="CVE-2026-126812 / GHSA-2qmp-cjw7-vvxj",
                    ))

    for cf in find_compose_files(target):
        svcs, lmap = extract_compose_services(cf)
        for sname, svc in svcs.items():
            if not isinstance(svc, dict):
                continue
            image = str(svc.get("image", ""))
            s_env = extract_service_env(svc, env_map, base_dir=base_dir)
            s_low = (image + " " + sname).lower()

            if "blueprintue" in s_low:
                if image and _is_vuln_bue(image):
                    findings.append(Finding(
                        rule_id="BUE-002",
                        severity="critical",
                        title="Vulnerable blueprintUE Self-Hosted version (< 4.3.7)",
                        file=str(cf),
                        line=lmap.get(f"{sname}.image", lmap.get(sname, 1)),
                        evidence=f"image: {image}",
                        remediation="Upgrade blueprintUE Self-Hosted Edition to >= 4.3.7.",
                        cve="CVE-2026-126812 / GHSA-2qmp-cjw7-vvxj",
                    ))
                if is_truthy(s_env.get("APP_DEBUG")) or s_env.get("APP_ENV", "").strip().lower() in ("local", "dev", "development"):
                    findings.append(Finding(
                        rule_id="BUE-005",
                        severity="medium",
                        title="blueprintUE debug/dev mode enabled in production",
                        file=str(cf),
                        line=lmap.get(f"{sname}.env.APP_DEBUG", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                        evidence=f"APP_DEBUG={s_env.get('APP_DEBUG', '')}, APP_ENV={s_env.get('APP_ENV', '')}",
                        remediation="Set APP_DEBUG=false and APP_ENV=prod.",
                    ))

            is_db = any(tok in s_low for tok in ("mariadb", "mysql", "percona")) or sname.lower() in ("db", "database", "bue-db")
            if is_db:
                for k in EMPTY_PW_KEYS:
                    if is_truthy(s_env.get(k)) and k not in env_seen:
                        findings.append(Finding(
                            rule_id="BUE-001",
                            severity="critical",
                            title="MariaDB/MySQL empty root password enabled in Compose service",
                            file=str(cf),
                            line=lmap.get(f"{sname}.env.{k}", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                            evidence=f"{sname}: {k}={s_env.get(k)}",
                            remediation=f"Remove {k} and enforce strong root password.",
                            cve="CVE-2026-126812 / GHSA-2qmp-cjw7-vvxj",
                        ))
                if has_host_network(svc):
                    findings.append(Finding(
                        rule_id="BUE-003",
                        severity="critical",
                        title="Database service uses network_mode: host (exposing 3306)",
                        file=str(cf),
                        line=lmap.get(f"{sname}.network_mode", lmap.get(sname, 1)),
                        evidence=f"{sname}: network_mode=host",
                        remediation="Remove network_mode: host and keep DB on an internal bridge network.",
                        cve="CVE-2026-126812 / GHSA-2qmp-cjw7-vvxj",
                    ))
                for idx, p in enumerate(svc.get("ports") or []):
                    host_ip, hp, cp, is_pub = parse_port_entry(p, env_map)
                    if is_pub and (cp == 3306 or (cp is None and hp == 3306)):
                        findings.append(Finding(
                            rule_id="BUE-003",
                            severity="critical",
                            title="MariaDB port 3306 publicly exposed on host interface",
                            file=str(cf),
                            line=lmap.get(f"{sname}.port.{idx}", lmap.get(f"{sname}.ports", lmap.get(sname, 1))),
                            evidence=f"{sname} port: {p} (host_ip={host_ip}, container_port={cp})",
                            remediation="Remove ports mapping or bind strictly to 127.0.0.1:3306:3306.",
                            cve="CVE-2026-126812 / GHSA-2qmp-cjw7-vvxj",
                        ))
                pw_file = (s_env.get("MYSQL_ROOT_PASSWORD_FILE") or s_env.get("MARIADB_ROOT_PASSWORD_FILE") or "").strip()
                pw = s_env.get("MYSQL_ROOT_PASSWORD") or s_env.get("MARIADB_ROOT_PASSWORD") or ""
                if not pw_file and is_weak_secret(pw, min_len=16):
                    findings.append(Finding(
                        rule_id="BUE-004",
                        severity="high",
                        title="Weak or missing MariaDB root password",
                        file=str(cf),
                        line=lmap.get(f"{sname}.env.MYSQL_ROOT_PASSWORD", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                        evidence=f"{sname} root password length={len(pw)}",
                        remediation="Use >= 16-char high-entropy secret or non-empty MYSQL_ROOT_PASSWORD_FILE.",
                    ))
    return findings
