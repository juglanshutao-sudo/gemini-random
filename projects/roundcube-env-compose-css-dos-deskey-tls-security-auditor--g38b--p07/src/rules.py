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
        if not is_target_service(svc_name, img, "roundcube"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "RCUBE-001", "HIGH", "Unpinned Roundcube Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.",
                compose_name, svc["image_line"], "Pin Roundcube to >= 1.6.20 or >= 1.7.5.",
            ))
        elif semver_lt(ver, (1, 6, 20)) or (ver[:2] == (1, 7) and semver_lt(ver, (1, 7, 5))):
            findings.append(Finding(
                "RCUBE-002", "HIGH", "Vulnerable to CVE-2026-114731 (CSS Proxy Memory Exhaustion DoS)",
                f"Roundcube tag '{tag}' (< 1.6.20 or 1.7.x < 1.7.5) is affected by CVE-2026-114731.",
                compose_name, svc["image_line"], "Upgrade Roundcube to >= 1.6.20 or >= 1.7.5.",
            ))

        des_raw, des_file, des_line = svc_env.get("ROUNDCUBEMAIL_DES_KEY", ("", compose_name, svc["image_line"]))
        des_val = resolve_var_ref(des_raw, svc_env)
        has_des_file = bool(svc_env.get("ROUNDCUBEMAIL_DES_KEY_FILE", ("", "", 0))[0])
        if not has_des_file and (is_weak_secret(des_val, min_len=24) or des_val == "rcmail-!24ByteDESkey*Str"):
            findings.append(Finding(
                "RCUBE-003", "CRITICAL", "Missing or Default ROUNDCUBEMAIL_DES_KEY",
                f"Service '{svc_name}' has weak/default 24-char ROUNDCUBEMAIL_DES_KEY.",
                des_file, des_line, "Generate a 24+ char random ROUNDCUBEMAIL_DES_KEY.",
            ))

        host_raw, h_file, h_line = svc_env.get("ROUNDCUBEMAIL_DEFAULT_HOST", ("", compose_name, svc["image_line"]))
        host_val = resolve_var_ref(host_raw, svc_env).lower()
        hosts = [h.strip() for h in host_val.split(",") if h.strip()]
        if any(not (h.startswith("tls://") or h.startswith("ssl://")) for h in hosts):
            findings.append(Finding(
                "RCUBE-004", "HIGH", "Unencrypted IMAP Backend (ROUNDCUBEMAIL_DEFAULT_HOST)",
                f"Service '{svc_name}' connects to IMAP '{host_val}' without tls:// or ssl://.",
                h_file, h_line, "Prefix ROUNDCUBEMAIL_DEFAULT_HOST with tls:// or ssl://.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "RCUBE-005", "MEDIUM", "Public Port Exposure",
                    f"Service '{svc_name}' exposes port '{pub}' publicly.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a TLS reverse proxy.",
                ))
    return findings
