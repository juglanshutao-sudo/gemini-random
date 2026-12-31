import os
from typing import List
from src.engine import (
    Finding, find_compose_file, parse_env_file, parse_compose_services, load_service_env,
    is_target_service, parse_image_tag, semver_lt, resolve_var_ref, is_public_port, is_weak_secret,
)


def _is_mw_151292_vuln(ver):
    maj, mino, pat, pre = ver
    if (maj, mino) == (1, 47):
        return semver_lt(ver, (1, 47, 1))
    if (maj, mino) == (1, 46):
        return semver_lt(ver, (1, 46, 5))
    if (maj, mino) == (1, 45):
        return semver_lt(ver, (1, 45, 9))
    if (maj, mino) == (1, 43):
        return semver_lt(ver, (1, 43, 14))
    return (maj, mino) < (1, 43) or (maj, mino) == (1, 44)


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
        if not is_target_service(svc_name, img, "mediawiki"):
            continue
        tag, ver = parse_image_tag(img)
        if ver is None:
            findings.append(Finding(
                "MW-001", "HIGH", "Unpinned MediaWiki Image Tag",
                f"Service '{svc_name}' uses unpinned image '{img}'.",
                compose_name, svc["image_line"], "Pin MediaWiki to >= 1.43.14 / 1.45.9 / 1.46.5 / 1.47.1.",
            ))
        elif _is_mw_151292_vuln(ver):
            findings.append(Finding(
                "MW-002", "CRITICAL", "Vulnerable to CVE-2026-151292 (Action API Output Injection / Disclosure)",
                f"MediaWiki tag '{tag}' is vulnerable to CVE-2026-151292 (CVSS 8.7).",
                compose_name, svc["image_line"], "Upgrade MediaWiki to >= 1.43.14, 1.45.9, 1.46.5, or 1.47.1.",
            ))

        sk_raw, sk_file, sk_line = svc_env.get("MW_SECRET_KEY", ("", compose_name, svc["image_line"]))
        has_sk_file = bool(svc_env.get("MW_SECRET_KEY_FILE", ("", "", 0))[0])
        if not has_sk_file and is_weak_secret(resolve_var_ref(sk_raw, svc_env), min_len=32):
            findings.append(Finding(
                "MW-003", "CRITICAL", "Missing or Weak MW_SECRET_KEY",
                f"Service '{svc_name}' has weak/missing MW_SECRET_KEY.",
                sk_file, sk_line, "Generate a >= 32-char high-entropy MW_SECRET_KEY (64-hex recommended).",
            ))

        db_pw, db_file, db_line = svc_env.get("MEDIAWIKI_DB_PASSWORD", ("", compose_name, svc["image_line"]))
        has_db_file = bool(svc_env.get("MEDIAWIKI_DB_PASSWORD_FILE", ("", "", 0))[0])
        if not has_db_file and is_weak_secret(resolve_var_ref(db_pw, svc_env), min_len=16):
            findings.append(Finding(
                "MW-004", "HIGH", "Missing or Weak MEDIAWIKI_DB_PASSWORD",
                f"Service '{svc_name}' has weak/missing MEDIAWIKI_DB_PASSWORD.",
                db_file, db_line, "Set a >= 16-char high-entropy MEDIAWIKI_DB_PASSWORD or *_FILE.",
            ))

        for p in svc["ports"]:
            pub = is_public_port(p)
            if pub:
                findings.append(Finding(
                    "MW-005", "MEDIUM", "Public Port Exposure",
                    f"Service '{svc_name}' exposes port '{pub}' publicly.",
                    compose_name, p["line"], "Bind to 127.0.0.1 behind a TLS reverse proxy.",
                ))
    return findings
