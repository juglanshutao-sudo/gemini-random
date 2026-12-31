import os
from typing import List
from src.engine import (
    Finding, parse_env_file, parse_compose_services, parse_image_tag,
    semver_lt, resolve_var_ref, is_public_port, is_weak_secret,
)


def audit_directory(target_dir: str) -> List[Finding]:
    findings: List[Finding] = []
    env_path = os.path.join(target_dir, ".env")
    compose_path = os.path.join(target_dir, "docker-compose.yml")
    base_env = parse_env_file(env_path)
    services = parse_compose_services(compose_path)

    for svc_name, svc in services.items():
        img = svc.get("image") or ""
        if "snipe" not in img.lower() and "snipe" not in svc_name.lower():
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "SNIPE-001", "HIGH", "Floating/Unpinned Snipe-IT Image Tag",
                f"Service '{svc_name}' uses non-exact image '{img}'; pin >= v8.8.4.",
                "docker-compose.yml", svc["image_line"], "Pin to snipe/snipe-it:v8.8.4 or newer.",
            ))
        else:
            if semver_lt(ver, (8, 8, 0)):
                findings.append(Finding(
                    "SNIPE-002", "HIGH", "Vulnerable to CVE-2026-145645 & CVE-2026-145625",
                    f"Snipe-IT tag '{tag}' (< 8.8.0) is affected by API license authz bypass and stored CSS injection.",
                    "docker-compose.yml", svc["image_line"], "Upgrade Snipe-IT to >= v8.8.4.",
                ))
            elif (8, 3, 0) <= ver[:3] and semver_lt(ver, (8, 8, 4)):
                findings.append(Finding(
                    "SNIPE-003", "HIGH", "Vulnerable to CVE-2026-161547",
                    f"Snipe-IT tag '{tag}' (< 8.8.4) is affected by authorization bypass via clone_image_from_id.",
                    "docker-compose.yml", svc["image_line"], "Upgrade Snipe-IT to >= v8.8.4.",
                ))

        svc_env = dict(base_env)
        svc_env.update(svc["env"])

        app_key_raw, ak_line = svc_env.get("APP_KEY", ("", svc["image_line"]))
        app_key = resolve_var_ref(app_key_raw, base_env)
        if is_weak_secret(app_key.replace("base64:", ""), min_len=32):
            findings.append(Finding(
                "SNIPE-004", "CRITICAL", "Missing or Weak APP_KEY",
                f"Service '{svc_name}' has weak/missing APP_KEY enabling session/cookie forgery.",
                "docker-compose.yml", ak_line, "Generate a 32-byte base64 Laravel APP_KEY via artisan key:generate.",
            ))

        dbg_raw, dbg_line = svc_env.get("APP_DEBUG", ("false", svc["image_line"]))
        if resolve_var_ref(dbg_raw, base_env).lower() in ("true", "1", "yes"):
            findings.append(Finding(
                "SNIPE-005", "HIGH", "APP_DEBUG Enabled in Production",
                f"Service '{svc_name}' sets APP_DEBUG=true, exposing stack traces and environment secrets.",
                "docker-compose.yml", dbg_line, "Set APP_DEBUG=false.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "SNIPE-006", "MEDIUM", "Snipe-IT Directly Exposed on Public Interface",
                    f"Port '{pub}' on '{svc_name}' is not bound to loopback.",
                    "docker-compose.yml", p["line"], "Bind to 127.0.0.1 and terminate TLS behind a reverse proxy.",
                ))
    return findings
