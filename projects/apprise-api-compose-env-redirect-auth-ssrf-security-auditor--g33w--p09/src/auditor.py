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
    parse_port_entry,
    has_host_network,
    is_truthy,
    is_falsy,
)

INSECURE_SCHEMES = ("http://", "http%3a", "json://", "form://", "xml://", "get://", "post://", "put://", "del://")


def _is_vuln_apprise(image: str) -> bool:
    tag, is_digest = extract_image_tag(image)
    if is_digest and tag is None:
        return False
    if not tag or tag in ("latest", "main"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return False
    # Fixed in v1.11.0; prereleases of 1.11.0 (e.g. 1.11.0-rc1) are still < 1.11.0
    return semver_lt(sv, (1, 11, 0))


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
            if "apprise" not in (image + " " + sname).lower():
                continue
            s_env = extract_service_env(svc, env_map, base_dir=base_dir)

            if image and _is_vuln_apprise(image):
                findings.append(Finding(
                    rule_id="APPR-001",
                    severity="high",
                    title="Vulnerable Apprise API version (< v1.11.0) — Cross-origin redirect auth leak",
                    file=str(cf),
                    line=lmap.get(f"{sname}.image", lmap.get(sname, 1)),
                    evidence=f"image: {image}",
                    remediation="Upgrade Apprise API to >= v1.11.0.",
                    cve="CVE-2026-59180 / GHSA-856c-92hv-3vxx",
                ))

            stateless = s_env.get("APPRISE_STATELESS_URLS", "").strip().lower()
            if any(sch in stateless for sch in INSECURE_SCHEMES):
                findings.append(Finding(
                    rule_id="APPR-002",
                    severity="high",
                    title="Insecure HTTP/webhook scheme in APPRISE_STATELESS_URLS (credential/SSRF risk)",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.APPRISE_STATELESS_URLS", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence="APPRISE_STATELESS_URLS contains insecure http/webhook scheme",
                    remediation="Use TLS schemes (https://, jsons://, forms://, xmls://) and restrict outbound redirects.",
                    cve="CVE-2026-59180 / GHSA-856c-92hv-3vxx",
                ))

            stateful_mode = s_env.get("APPRISE_STATEFUL_MODE", "").strip().lower()
            if is_falsy(s_env.get("APPRISE_CONFIG_LOCK")) and stateful_mode != "disabled":
                findings.append(Finding(
                    rule_id="APPR-003",
                    severity="high",
                    title="Apprise stateful configuration unlocked (APPRISE_CONFIG_LOCK=no)",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.APPRISE_CONFIG_LOCK", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence=f"APPRISE_CONFIG_LOCK={s_env.get('APPRISE_CONFIG_LOCK')}",
                    remediation="Set APPRISE_CONFIG_LOCK=yes or APPRISE_STATEFUL_MODE=disabled.",
                ))

            rec_raw = s_env.get("APPRISE_RECURSION_MAX", "").strip()
            if rec_raw.isdigit() and int(rec_raw) > 1:
                findings.append(Finding(
                    rule_id="APPR-004",
                    severity="medium",
                    title="Excessive APPRISE_RECURSION_MAX (> 1)",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.APPRISE_RECURSION_MAX", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence=f"APPRISE_RECURSION_MAX={rec_raw}",
                    remediation="Keep APPRISE_RECURSION_MAX <= 1 to limit recursive config fetch SSRF.",
                ))

            if is_truthy(s_env.get("APPRISE_ADMIN")) or is_truthy(s_env.get("APPRISE_DEBUG")):
                findings.append(Finding(
                    rule_id="APPR-005",
                    severity="medium",
                    title="Apprise admin/diagnostics endpoints enabled",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.APPRISE_ADMIN", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence="APPRISE_ADMIN=y",
                    remediation="Set APPRISE_ADMIN=n in production.",
                ))

            if has_host_network(svc):
                findings.append(Finding(
                    rule_id="APPR-006",
                    severity="medium",
                    title="Apprise API uses network_mode: host",
                    file=str(cf),
                    line=lmap.get(f"{sname}.network_mode", lmap.get(sname, 1)),
                    evidence="network_mode: host",
                    remediation="Bind 127.0.0.1:8000:8000 behind an authenticated reverse proxy.",
                ))
            for idx, p in enumerate(svc.get("ports") or []):
                host_ip, hp, cp, is_pub = parse_port_entry(p, env_map)
                if is_pub:
                    findings.append(Finding(
                        rule_id="APPR-006",
                        severity="medium",
                        title=f"Apprise API port {cp or hp} exposed on {host_ip}",
                        file=str(cf),
                        line=lmap.get(f"{sname}.port.{idx}", lmap.get(f"{sname}.ports", lmap.get(sname, 1))),
                        evidence=f"port: {p}",
                        remediation="Bind 127.0.0.1:8000:8000 behind an authenticated reverse proxy.",
                    ))
    return findings
