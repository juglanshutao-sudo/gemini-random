from pathlib import Path
from typing import List
from .engine import (
    Finding,
    parse_env_file,
    find_compose_files,
    extract_compose_services,
    extract_service_env,
    extract_image_tag,
    parse_semver,
    semver_lt,
    semver_lte,
    parse_port_entry,
    has_host_network,
    is_weak_secret,
    is_truthy,
)


def audit_target(target_path: str) -> List[Finding]:
    target = Path(target_path)
    base_dir = target if target.is_dir() else target.parent
    findings: List[Finding] = []
    env_map, _ = parse_env_file(base_dir / ".env")

    for cf in find_compose_files(target):
        svcs, lmap = extract_compose_services(cf)
        for sname, svc in svcs.items():
            if not isinstance(svc, dict):
                continue
            image = str(svc.get("image", ""))
            s_low = (image + " " + sname).lower()
            if not any(tok in s_low for tok in ("calibre-web", "calibreweb", "cwa")):
                continue
            s_env = extract_service_env(svc, env_map, base_dir=base_dir)
            tag, is_digest = extract_image_tag(image)
            sv = parse_semver(tag) if tag else None
            is_cwa = any(tok in s_low for tok in ("automated", "crocodilestick", "cwa"))

            if is_cwa:
                if (not is_digest and (not tag or tag in ("latest", "main"))) or (sv and semver_lte(sv, (4, 0, 6))):
                    findings.append(Finding(
                        rule_id="CW-001",
                        severity="high",
                        title="Vulnerable Calibre-Web-Automated (<= 4.0.6) — Kobo auth-token authorization flaw",
                        file=str(cf),
                        line=lmap.get(f"{sname}.image", lmap.get(sname, 1)),
                        evidence=f"image: {image}",
                        remediation="Upgrade Calibre-Web-Automated past 4.0.6.",
                        cve="CVE-2026-7713 / GHSA-4hgq-jjgj-6jwm",
                    ))
            else:
                if (not is_digest and (not tag or tag in ("latest", "main"))) or (sv and semver_lt(sv, (0, 6, 28))):
                    findings.append(Finding(
                        rule_id="CW-001",
                        severity="high",
                        title="Vulnerable Calibre-Web (< 0.6.28) — Missing authorization on /shelf/<id>/<sort>",
                        file=str(cf),
                        line=lmap.get(f"{sname}.image", lmap.get(sname, 1)),
                        evidence=f"image: {image}",
                        remediation="Upgrade Calibre-Web to >= 0.6.28.",
                        cve="CVE-2026-162114 / GHSA-2g8m-qg44-jfmp",
                    ))

            if any(is_truthy(s_env.get(k)) for k in ("CW_ALLOW_ANONYMOUS_SHELF", "CALIBRE_ANON_BROWSE", "ALLOW_ANONYMOUS_BROWSE")):
                findings.append(Finding(
                    rule_id="CW-002",
                    severity="high",
                    title="Anonymous shelf browsing enabled",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.CW_ALLOW_ANONYMOUS_SHELF", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence="CW_ALLOW_ANONYMOUS_SHELF / CALIBRE_ANON_BROWSE enabled",
                    remediation="Disable anonymous shelf access and enforce per-user ACLs.",
                    cve="CVE-2026-162114 / GHSA-2g8m-qg44-jfmp",
                ))
            if (is_truthy(s_env.get("KOBO_SYNC_ENABLED")) and is_truthy(s_env.get("KOBO_SKIP_TOKEN_CHECK"))) or is_truthy(s_env.get("CALIBRE_WEB_ENABLE_REGISTRATION")):
                findings.append(Finding(
                    rule_id="CW-003",
                    severity="critical",
                    title="Kobo sync enabled with token ownership check bypassed",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.KOBO_SKIP_TOKEN_CHECK", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence="KOBO_SKIP_TOKEN_CHECK=true",
                    remediation="Enforce strict Kobo auth-token ownership verification.",
                    cve="CVE-2026-7713 / GHSA-4hgq-jjgj-6jwm",
                ))

            # Fail-closed secret check: missing FLASK_SECRET_KEY & missing non-empty *_FILE
            sk_file = s_env.get("FLASK_SECRET_KEY_FILE", "").strip()
            sk = s_env.get("FLASK_SECRET_KEY", "")
            if not sk_file and is_weak_secret(sk, min_len=24):
                findings.append(Finding(
                    rule_id="CW-004",
                    severity="high",
                    title="Missing or weak Flask session secret key",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.FLASK_SECRET_KEY", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence=f"FLASK_SECRET_KEY length={len(sk)}",
                    remediation="Provide a >= 24-char random FLASK_SECRET_KEY or non-empty FLASK_SECRET_KEY_FILE.",
                ))

            if (is_truthy(s_env.get("CW_TRUST_REVERSE_PROXY_HEADER")) and not s_env.get("CW_TRUSTED_PROXY_IPS", "").strip()) or is_truthy(s_env.get("CALIBRE_WEB_DEBUG")):
                findings.append(Finding(
                    rule_id="CW-005",
                    severity="high",
                    title="Reverse proxy auth header trusted without trusted proxy IP allowlist",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.CW_TRUST_REVERSE_PROXY_HEADER", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence="CW_TRUST_REVERSE_PROXY_HEADER=true with empty CW_TRUSTED_PROXY_IPS",
                    remediation="Set CW_TRUSTED_PROXY_IPS to your reverse proxy subnet.",
                ))

            if has_host_network(svc):
                findings.append(Finding(
                    rule_id="CW-006",
                    severity="medium",
                    title="Calibre-Web uses network_mode: host",
                    file=str(cf),
                    line=lmap.get(f"{sname}.network_mode", lmap.get(sname, 1)),
                    evidence="network_mode: host",
                    remediation="Bind 127.0.0.1:8083:8083 behind a TLS reverse proxy.",
                ))
            for idx, p in enumerate(svc.get("ports") or []):
                host_ip, hp, cp, is_pub = parse_port_entry(p, env_map)
                if is_pub:
                    findings.append(Finding(
                        rule_id="CW-006",
                        severity="medium",
                        title=f"Calibre-Web port {cp or hp} exposed on {host_ip}",
                        file=str(cf),
                        line=lmap.get(f"{sname}.port.{idx}", lmap.get(f"{sname}.ports", lmap.get(sname, 1))),
                        evidence=f"port: {p}",
                        remediation="Bind 127.0.0.1:8083:8083 behind a TLS reverse proxy.",
                    ))
    return findings
