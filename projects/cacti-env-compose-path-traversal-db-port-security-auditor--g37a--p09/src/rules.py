import os
from typing import List
from src.engine import (
    Finding, parse_env_file, parse_compose_services, parse_image_tag,
    semver_le, resolve_var_ref, is_public_port, is_weak_secret,
)


def audit_directory(target_dir: str) -> List[Finding]:
    findings: List[Finding] = []
    base_env = parse_env_file(os.path.join(target_dir, ".env"))
    services = parse_compose_services(os.path.join(target_dir, "docker-compose.yml"))

    for svc_name, svc in services.items():
        img = svc.get("image") or ""
        if "cacti" not in img.lower() and "cacti" not in svc_name.lower():
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "CACTI-001", "HIGH", "Floating/Unpinned Cacti Image Tag",
                f"Service '{svc_name}' uses non-exact image '{img}'; pin >= 1.2.31.",
                "docker-compose.yml", svc["image_line"], "Pin to cacti:1.2.31 or newer.",
            ))
        elif semver_le(ver, (1, 2, 30)):
            findings.append(Finding(
                "CACTI-002", "HIGH", "Vulnerable to CVE-2026-39899 (Unauthenticated Path Traversal)",
                f"Cacti '{tag}' (<= 1.2.30) is vulnerable to path traversal in package_import.php.",
                "docker-compose.yml", svc["image_line"], "Upgrade Cacti to >= 1.2.31.",
            ))

        svc_env = dict(base_env)
        svc_env.update(svc["env"])
        db_pw_raw, pw_line = svc_env.get("DB_PASS", ("", svc["image_line"]))
        if is_weak_secret(resolve_var_ref(db_pw_raw, base_env), min_len=16):
            findings.append(Finding(
                "CACTI-003", "HIGH", "Weak or Missing DB_PASS",
                f"Service '{svc_name}' sets a weak or missing Cacti DB_PASS.",
                "docker-compose.yml", pw_line, "Use a >=16-character high-entropy DB_PASS.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "CACTI-004", "MEDIUM", "Cacti Management UI Directly Exposed",
                    f"Port '{pub}' on '{svc_name}' exposes Cacti on non-loopback interface.",
                    "docker-compose.yml", p["line"], "Bind to 127.0.0.1 and restrict to admin VLAN/VPN.",
                ))
    return findings
