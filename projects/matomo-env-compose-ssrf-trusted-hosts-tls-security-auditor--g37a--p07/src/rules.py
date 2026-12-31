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
        if "matomo" not in img.lower() and "matomo" not in svc_name.lower():
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "MATOMO-001", "HIGH", "Floating/Unpinned Matomo Image Tag",
                f"Service '{svc_name}' uses non-exact image '{img}'; pin exact patched version.",
                "docker-compose.yml", svc["image_line"], "Pin to matomo:5.11.3-apache or newer.",
            ))
        elif semver_le(ver, (5, 11, 2)):
            findings.append(Finding(
                "MATOMO-002", "HIGH", "Vulnerable to CVE-2026-78850 (SiteContentDetector SSRF)",
                f"Matomo '{tag}' (<= 5.11.2) is affected by SiteContentDetector/SitesManager SSRF.",
                "docker-compose.yml", svc["image_line"], "Upgrade Matomo > 5.11.2 and restrict outbound egress to private IPs.",
            ))

        svc_env = dict(base_env)
        svc_env.update(svc["env"])
        db_pw_raw, pw_line = svc_env.get("MATOMO_DATABASE_PASSWORD", ("", svc["image_line"]))
        if is_weak_secret(resolve_var_ref(db_pw_raw, base_env), min_len=16):
            findings.append(Finding(
                "MATOMO-003", "HIGH", "Weak or Missing MATOMO_DATABASE_PASSWORD",
                f"Service '{svc_name}' configures a weak or missing database password.",
                "docker-compose.yml", pw_line, "Use a high-entropy >=16-char database password.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "MATOMO-004", "MEDIUM", "Matomo Directly Exposed on Public Interface",
                    f"Port '{pub}' on '{svc_name}' is publicly exposed without loopback restriction.",
                    "docker-compose.yml", p["line"], "Bind to 127.0.0.1 behind a TLS reverse proxy with egress filtering.",
                ))
    return findings
