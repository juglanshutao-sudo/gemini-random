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
    is_weak_secret,
    is_truthy,
)

SOCK_PATHS = ("/var/run/docker.sock", "/run/docker.sock", "/run/podman/podman.sock")


def _is_vuln_openclaw(image: str) -> bool:
    tag, is_digest = extract_image_tag(image)
    if is_digest and tag is None:
        return False
    if not tag or tag in ("latest", "main", "edge"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return False
    return semver_lt(sv, (2026, 1, 29))


def _is_writable_sock_mount(vol) -> bool:
    if isinstance(vol, dict):
        src = str(vol.get("source", ""))
        tgt = str(vol.get("target", ""))
        if any(sp in src or sp in tgt for sp in SOCK_PATHS):
            return not bool(vol.get("read_only", False))
        return False
    s = str(vol).strip()
    parts = s.split(":")
    if len(parts) < 2:
        return False
    src, tgt = parts[0], parts[1]
    mode = parts[2] if len(parts) >= 3 else "rw"
    if any(sp in src or sp in tgt for sp in SOCK_PATHS):
        mode_tokens = {tok.strip().lower() for tok in mode.split(",")}
        return "ro" not in mode_tokens
    return False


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
            s_env = extract_service_env(svc, env_map, base_dir=base_dir)
            is_oc = "openclaw" in (image + " " + sname).lower()

            if is_oc and image and _is_vuln_openclaw(image):
                findings.append(Finding(
                    rule_id="OCLAW-001",
                    severity="high",
                    title="Vulnerable OpenClaw version (< v2026.1.29) — Docker PATH command injection",
                    file=str(cf),
                    line=lmap.get(f"{sname}.image", lmap.get(sname, 1)),
                    evidence=f"image: {image}",
                    remediation="Upgrade OpenClaw to >= v2026.1.29.",
                    cve="CVE-2026-24763 / GHSA-mc68-q9jw-2h3v",
                ))

            caps = [str(c).upper() for c in (svc.get("cap_add") or [])]
            sec_opts = [str(o).lower() for o in (svc.get("security_opt") or [])]
            if (
                is_truthy(svc.get("privileged"))
                or any(c in ("SYS_ADMIN", "ALL") for c in caps)
                or str(svc.get("pid", "")).strip().lower() == "host"
                or any("unconfined" in o for o in sec_opts)
            ):
                findings.append(Finding(
                    rule_id="OCLAW-002",
                    severity="critical",
                    title="Privileged container or escape-equivalent capability enabled",
                    file=str(cf),
                    line=lmap.get(f"{sname}.privileged", lmap.get(f"{sname}.cap_add", lmap.get(sname, 1))),
                    evidence=f"{sname}: privileged={svc.get('privileged')}, cap_add={caps}, pid={svc.get('pid')}",
                    remediation="Disable privileged, drop SYS_ADMIN/ALL, and remove pid: host / unconfined security_opt.",
                    cve="CVE-2026-24763 / GHSA-mc68-q9jw-2h3v",
                ))

            for idx, vol in enumerate(svc.get("volumes") or []):
                if _is_writable_sock_mount(vol):
                    findings.append(Finding(
                        rule_id="OCLAW-003",
                        severity="critical",
                        title="Writable container runtime socket mounted into container",
                        file=str(cf),
                        line=lmap.get(f"{sname}.vol.{idx}", lmap.get(f"{sname}.volumes", lmap.get(sname, 1))),
                        evidence=f"volume: {vol}",
                        remediation="Remove socket mount or isolate behind a read-only proxy.",
                        cve="CVE-2026-24763 / GHSA-mc68-q9jw-2h3v",
                    ))
            if s_env.get("DOCKER_HOST", "").strip().lower().startswith("tcp://"):
                findings.append(Finding(
                    rule_id="OCLAW-003",
                    severity="critical",
                    title="Unauthenticated TCP DOCKER_HOST daemon exposure",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.DOCKER_HOST", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence=f"DOCKER_HOST={s_env.get('DOCKER_HOST')}",
                    remediation="Use TLS-authenticated socket proxy instead of tcp:// DOCKER_HOST.",
                    cve="CVE-2026-24763 / GHSA-mc68-q9jw-2h3v",
                ))

            if any(is_truthy(s_env.get(k)) for k in ("OPENCLAW_ALLOW_CUSTOM_PATH", "OPENCLAW_UNSAFE_EXEC", "OPENCLAW_SANDBOX_ALLOW_USER_ENV")):
                findings.append(Finding(
                    rule_id="OCLAW-004",
                    severity="high",
                    title="Custom PATH override / unsafe Docker exec flag enabled",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.OPENCLAW_ALLOW_CUSTOM_PATH", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence="OPENCLAW_ALLOW_CUSTOM_PATH / OPENCLAW_UNSAFE_EXEC enabled",
                    remediation="Disable custom PATH overrides and restrict sandbox exec.",
                    cve="CVE-2026-24763 / GHSA-mc68-q9jw-2h3v",
                ))

            tok_file = s_env.get("OPENCLAW_GATEWAY_TOKEN_FILE", "").strip()
            tok = s_env.get("OPENCLAW_GATEWAY_TOKEN", "")
            if is_oc and not tok_file and is_weak_secret(tok, min_len=24):
                findings.append(Finding(
                    rule_id="OCLAW-005",
                    severity="high",
                    title="Weak or missing OpenClaw gateway auth token",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.OPENCLAW_GATEWAY_TOKEN", lmap.get(f"{sname}.environment", lmap.get(sname, 1))),
                    evidence=f"token length={len(tok)}",
                    remediation="Set a >= 24-char random OPENCLAW_GATEWAY_TOKEN or non-empty *_FILE.",
                ))

            if is_oc and has_host_network(svc):
                findings.append(Finding(
                    rule_id="OCLAW-006",
                    severity="medium",
                    title="OpenClaw uses network_mode: host",
                    file=str(cf),
                    line=lmap.get(f"{sname}.network_mode", lmap.get(sname, 1)),
                    evidence="network_mode: host",
                    remediation="Bind OpenClaw to 127.0.0.1 behind a reverse proxy.",
                ))
            for idx, p in enumerate(svc.get("ports") or []):
                host_ip, hp, cp, is_pub = parse_port_entry(p, env_map)
                if is_oc and is_pub:
                    findings.append(Finding(
                        rule_id="OCLAW-006",
                        severity="medium",
                        title=f"OpenClaw port {cp or hp} exposed on {host_ip}",
                        file=str(cf),
                        line=lmap.get(f"{sname}.port.{idx}", lmap.get(f"{sname}.ports", lmap.get(sname, 1))),
                        evidence=f"port: {p}",
                        remediation="Bind to 127.0.0.1 behind an authenticated TLS reverse proxy.",
                    ))
    return findings
