import os
from typing import List
from src.engine import (
    Finding, parse_env_file, parse_compose_services, parse_image_tag,
    semver_lt, resolve_var_ref, is_public_port, is_weak_secret,
)


def audit_directory(target_dir: str) -> List[Finding]:
    findings: List[Finding] = []
    base_env = parse_env_file(os.path.join(target_dir, ".env"))
    services = parse_compose_services(os.path.join(target_dir, "docker-compose.yml"))

    for svc_name, svc in services.items():
        img = svc.get("image") or ""
        if "peertube" not in img.lower() and "peertube" not in svc_name.lower():
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "PT-001", "HIGH", "Floating/Unpinned PeerTube Image Tag",
                f"Service '{svc_name}' uses non-exact image '{img}'; pin >= 8.2.2.",
                "docker-compose.yml", svc["image_line"], "Pin to chocobozzz/peertube:v8.2.2-bookworm or newer.",
            ))
        else:
            if semver_lt(ver, (8, 1, 6)):
                findings.append(Finding(
                    "PT-002", "CRITICAL", "Vulnerable to CVE-2026-73211 (Unauthenticated ActivityPub SQLi)",
                    f"PeerTube '{tag}' (< 8.1.6) allows remote SQLi via ActorFollowModel.updateScore().",
                    "docker-compose.yml", svc["image_line"], "Upgrade PeerTube to >= 8.2.2 immediately.",
                ))
            if semver_lt(ver, (8, 2, 2)):
                findings.append(Finding(
                    "PT-003", "HIGH", "Vulnerable to CVE-2026-57167 (Stored JSON-LD XSS)",
                    f"PeerTube '{tag}' (< 8.2.2) embeds unescaped video metadata in JSON-LD script tags.",
                    "docker-compose.yml", svc["image_line"], "Upgrade PeerTube to >= 8.2.2.",
                ))

        svc_env = dict(base_env)
        svc_env.update(svc["env"])
        sec_raw, sec_line = svc_env.get("PEERTUBE_SECRET", ("", svc["image_line"]))
        if is_weak_secret(resolve_var_ref(sec_raw, base_env), min_len=32):
            findings.append(Finding(
                "PT-004", "CRITICAL", "Weak or Missing PEERTUBE_SECRET",
                f"Service '{svc_name}' has weak/missing PEERTUBE_SECRET.",
                "docker-compose.yml", sec_line, "Generate 64-hex PEERTUBE_SECRET via openssl rand -hex 32.",
            ))

        https_raw, https_line = svc_env.get("PEERTUBE_WEBSERVER_HTTPS", ("true", svc["image_line"]))
        if resolve_var_ref(https_raw, base_env).lower() in ("false", "0", "no"):
            findings.append(Finding(
                "PT-005", "HIGH", "PEERTUBE_WEBSERVER_HTTPS Disabled",
                f"Service '{svc_name}' disables HTTPS in webserver config.",
                "docker-compose.yml", https_line, "Set PEERTUBE_WEBSERVER_HTTPS=true behind TLS proxy.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "PT-006", "MEDIUM", "PeerTube Directly Exposed on Public Interface",
                    f"Port '{pub}' on '{svc_name}' is not bound to loopback.",
                    "docker-compose.yml", p["line"], "Bind to 127.0.0.1:9000:9000 behind reverse proxy.",
                ))
    return findings
