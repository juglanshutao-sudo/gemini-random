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
        if not is_target_service(svc_name, img, "matomo"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "MATOMO-001", "HIGH", "Floating/Unpinned Matomo Image Tag",
                f"Service '{svc_name}' uses non-exact image '{img}'; pin exact patched version.",
                compose_name, svc["image_line"], "Pin to matomo:5.11.3-apache or newer.",
            ))
        elif semver_lt(ver, (5, 11, 3)):
            findings.append(Finding(
                "MATOMO-002", "HIGH", "Vulnerable to CVE-2026-78850 (SiteContentDetector SSRF)",
                f"Matomo '{tag}' (<= 5.11.2 or < 5.11.3) is affected by SiteContentDetector/SitesManager SSRF.",
                compose_name, svc["image_line"], "Upgrade Matomo >= 5.11.3 and restrict outbound egress to private IPs.",
            ))

        db_pw_raw, pw_file, pw_line = svc_env.get("MATOMO_DATABASE_PASSWORD", ("", compose_name, svc["image_line"]))
        if is_weak_secret(resolve_var_ref(db_pw_raw, svc_env), min_len=16):
            findings.append(Finding(
                "MATOMO-003", "HIGH", "Weak or Missing MATOMO_DATABASE_PASSWORD",
                f"Service '{svc_name}' configures a weak or missing database password.",
                pw_file, pw_line, "Use a high-entropy >=16-char database password.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "MATOMO-004", "MEDIUM", "Matomo Directly Exposed on Public Interface",
                    f"Port '{pub}' on '{svc_name}' is publicly exposed without loopback restriction.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a TLS reverse proxy with egress filtering.",
                ))
    return findings
