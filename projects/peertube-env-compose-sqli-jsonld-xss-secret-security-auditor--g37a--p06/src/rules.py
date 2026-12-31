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
        if not is_target_service(svc_name, img, "peertube"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "PT-001", "HIGH", "Floating/Unpinned PeerTube Image Tag",
                f"Service '{svc_name}' uses non-exact image '{img}'; pin >= 8.2.2.",
                compose_name, svc["image_line"], "Pin to chocobozzz/peertube:v8.2.2-bookworm or newer.",
            ))
        else:
            if semver_lt(ver, (8, 1, 6)):
                findings.append(Finding(
                    "PT-002", "CRITICAL", "Vulnerable to CVE-2026-73211 (Unauthenticated ActivityPub SQLi)",
                    f"PeerTube '{tag}' (< 8.1.6) allows remote SQLi via ActorFollowModel.updateScore().",
                    compose_name, svc["image_line"], "Upgrade PeerTube to >= 8.2.2 immediately.",
                ))
            if semver_lt(ver, (8, 2, 2)):
                findings.append(Finding(
                    "PT-003", "HIGH", "Vulnerable to CVE-2026-57167 (Stored JSON-LD XSS)",
                    f"PeerTube '{tag}' (< 8.2.2) embeds unescaped video metadata in JSON-LD script tags.",
                    compose_name, svc["image_line"], "Upgrade PeerTube to >= 8.2.2.",
                ))

        sec_raw, sec_file, sec_line = svc_env.get("PEERTUBE_SECRET", ("", compose_name, svc["image_line"]))
        if is_weak_secret(resolve_var_ref(sec_raw, svc_env), min_len=32):
            findings.append(Finding(
                "PT-004", "CRITICAL", "Weak or Missing PEERTUBE_SECRET",
                f"Service '{svc_name}' has weak/missing PEERTUBE_SECRET.",
                sec_file, sec_line, "Generate 64-hex PEERTUBE_SECRET via openssl rand -hex 32.",
            ))

        https_raw, https_file, https_line = svc_env.get("PEERTUBE_WEBSERVER_HTTPS", ("true", compose_name, svc["image_line"]))
        if resolve_var_ref(https_raw, svc_env).lower() in ("false", "0", "no"):
            findings.append(Finding(
                "PT-005", "HIGH", "PEERTUBE_WEBSERVER_HTTPS Disabled",
                f"Service '{svc_name}' disables HTTPS in webserver config.",
                https_file, https_line, "Set PEERTUBE_WEBSERVER_HTTPS=true behind TLS proxy.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "PT-006", "MEDIUM", "PeerTube Directly Exposed on Public Interface",
                    f"Port '{pub}' on '{svc_name}' is not bound to loopback.",
                    compose_name, p["line"], "Bind to 127.0.0.1:9000:9000 behind reverse proxy.",
                ))
    return findings
