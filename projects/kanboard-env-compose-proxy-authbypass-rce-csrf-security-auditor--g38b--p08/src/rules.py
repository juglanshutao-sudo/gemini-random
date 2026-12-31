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
        if not is_target_service(svc_name, img, "kanboard"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "KANB-001", "HIGH", "Unpinned Kanboard Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.",
                compose_name, svc["image_line"], "Pin Kanboard to >= v1.2.51.",
            ))
        else:
            if semver_lt(ver, (1, 2, 49)):
                findings.append(Finding(
                    "KANB-002", "CRITICAL", "Vulnerable to CVE-2026-21881 (Reverse Proxy Header Auth Bypass)",
                    f"Kanboard tag '{tag}' (< 1.2.49) trusts spoofed proxy auth headers without TRUSTED_PROXY_NETWORKS.",
                    compose_name, svc["image_line"], "Upgrade Kanboard to >= v1.2.51.",
                ))
            if semver_lt(ver, (1, 2, 50)):
                findings.append(Finding(
                    "KANB-003", "CRITICAL", "Vulnerable to CVE-2026-25924 (RCE) / CVE-2026-24885 (CSRF)",
                    f"Kanboard tag '{tag}' (< 1.2.50) is affected by plugin RCE bypass and CSRF.",
                    compose_name, svc["image_line"], "Upgrade Kanboard to >= v1.2.51.",
                ))
            if semver_lt(ver, (1, 2, 51)):
                findings.append(Finding(
                    "KANB-004", "HIGH", "Vulnerable to CVE-2026-33058 (Database Dump)",
                    f"Kanboard tag '{tag}' (< 1.2.51) allows unauthorized database dump.",
                    compose_name, svc["image_line"], "Upgrade Kanboard to >= v1.2.51.",
                ))

        rpa_raw, rpa_file, rpa_line = svc_env.get("REVERSE_PROXY_AUTH", ("false", compose_name, svc["image_line"]))
        tpn_raw, _, _ = svc_env.get("TRUSTED_PROXY_NETWORKS", ("", compose_name, svc["image_line"]))
        tpn_val = resolve_var_ref(tpn_raw, svc_env).strip()
        tpn_wild = any(tok.strip() in ("0.0.0.0/0", "::/0", "*") for tok in tpn_val.split(",") if tok.strip())
        if resolve_var_ref(rpa_raw, svc_env).lower() in ("true", "1", "yes", "on") and (not tpn_val or tpn_wild):
            findings.append(Finding(
                "KANB-005", "CRITICAL", "REVERSE_PROXY_AUTH Enabled Without TRUSTED_PROXY_NETWORKS",
                f"Service '{svc_name}' enables REVERSE_PROXY_AUTH without restricting TRUSTED_PROXY_NETWORKS.",
                rpa_file, rpa_line, "Set TRUSTED_PROXY_NETWORKS to your reverse proxy CIDR or disable REVERSE_PROXY_AUTH.",
            ))

        db_pw, db_file, db_line = svc_env.get("DB_PASSWORD", ("", compose_name, svc["image_line"]))
        if db_pw and is_weak_secret(resolve_var_ref(db_pw, svc_env), min_len=16):
            findings.append(Finding(
                "KANB-006", "HIGH", "Weak DB_PASSWORD",
                f"Service '{svc_name}' sets a weak DB_PASSWORD.",
                db_file, db_line, "Use a >= 16-char high-entropy DB_PASSWORD.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "KANB-007", "MEDIUM", "Public Port Exposure",
                    f"Service '{svc_name}' exposes port '{pub}' publicly.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a reverse proxy.",
                ))
    return findings
