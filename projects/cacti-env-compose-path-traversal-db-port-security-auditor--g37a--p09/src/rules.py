import os
from typing import List
from src.engine import (
    Finding, find_compose_file, parse_env_file, parse_compose_services, load_service_env,
    is_target_service, parse_image_tag, semver_lt, resolve_var_ref, is_public_port, is_weak_secret,
)


def audit_directory(target_dir: str) -> List[Finding]:
    findings: List[Finding] = []
    compose_name = find_compose_file(target_dir)
    if not compose_name:
        return findings
    base_env = parse_env_file(os.path.join(target_dir, ".env"), label=".env")
    services = parse_compose_services(target_dir, compose_name)

    for svc_name, svc in services.items():
        svc_env = load_service_env(target_dir, base_env, svc)
        img = resolve_var_ref(svc.get("image") or "", svc_env)
        if not is_target_service(svc_name, img, "cacti"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "CACTI-001", "HIGH", "Floating/Unpinned Cacti Image Tag",
                f"Service '{svc_name}' uses non-exact image '{img}'; pin >= 1.2.31.",
                compose_name, svc["image_line"], "Pin to cacti:1.2.31 or newer.",
            ))
        elif semver_lt(ver, (1, 2, 31)):
            findings.append(Finding(
                "CACTI-002", "HIGH", "Vulnerable to CVE-2026-39899 (Unauthenticated Path Traversal)",
                f"Cacti '{tag}' (<= 1.2.30 or < 1.2.31) is vulnerable to path traversal in package_import.php.",
                compose_name, svc["image_line"], "Upgrade Cacti to >= 1.2.31.",
            ))

        db_pw_raw, pw_file, pw_line = svc_env.get("DB_PASS", ("", compose_name, svc["image_line"]))
        if is_weak_secret(resolve_var_ref(db_pw_raw, svc_env), min_len=16):
            findings.append(Finding(
                "CACTI-003", "HIGH", "Weak or Missing DB_PASS",
                f"Service '{svc_name}' sets a weak or missing Cacti DB_PASS.",
                pw_file, pw_line, "Use a >=16-character high-entropy DB_PASS.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "CACTI-004", "MEDIUM", "Cacti Management UI Directly Exposed",
                    f"Port '{pub}' on '{svc_name}' exposes Cacti on non-loopback interface.",
                    compose_name, p["line"], "Bind to 127.0.0.1 and restrict to admin VLAN/VPN.",
                ))
    return findings
