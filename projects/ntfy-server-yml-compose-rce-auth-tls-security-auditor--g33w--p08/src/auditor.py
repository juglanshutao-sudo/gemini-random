from pathlib import Path
from typing import List, Set
import yaml
from .engine import (
    Finding,
    parse_env_file,
    find_compose_files,
    extract_compose_services,
    extract_yaml_key_lines,
    extract_service_env,
    extract_image_tag,
    parse_semver,
    semver_lt,
    parse_port_entry,
    has_host_network,
    is_truthy,
)


def _is_vuln_ntfy(image: str) -> bool:
    tag, is_digest = extract_image_tag(image)
    if is_digest and tag is None:
        return False
    if not tag or tag in ("latest", "main"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return False
    return semver_lt(sv, (2, 22, 0))


def _cmd_tokens(svc: dict) -> List[str]:
    out: List[str] = []
    for k in ("entrypoint", "command"):
        v = svc.get(k)
        if isinstance(v, list):
            out.extend(str(x) for x in v)
        elif isinstance(v, str):
            out.extend(v.split())
    return out


def _cmd_flag_value(tokens: List[str], flag: str) -> str:
    for i, tok in enumerate(tokens):
        if tok == flag and i + 1 < len(tokens):
            return tokens[i + 1].strip()
        if tok.startswith(flag + "="):
            return tok.split("=", 1)[1].strip()
    return ""


def audit_target(target_path: str) -> List[Finding]:
    target = Path(target_path)
    base_dir = target if target.is_dir() else target.parent
    findings: List[Finding] = []
    env_map, _ = parse_env_file(base_dir / ".env")
    server_ymls: Set[Path] = set()

    for cname in ("server.yml", "server.yaml", "config/server.yml", "config/server.yaml"):
        p = base_dir / cname
        if p.exists():
            server_ymls.add(p.resolve())

    for cf in find_compose_files(target):
        svcs, lmap = extract_compose_services(cf)
        for sname, svc in svcs.items():
            if not isinstance(svc, dict):
                continue
            image = str(svc.get("image", ""))
            if "ntfy" not in (image + " " + sname).lower():
                continue
            s_env = extract_service_env(svc, env_map, base_dir=base_dir)
            tokens = _cmd_tokens(svc)

            # Discover mounted server.yml paths
            for vol in svc.get("volumes") or []:
                src = vol.get("source", "") if isinstance(vol, dict) else str(vol).split(":")[0]
                if src:
                    cand = (base_dir / src).resolve()
                    if cand.is_file() and cand.suffix in (".yml", ".yaml"):
                        server_ymls.add(cand)
                    elif cand.is_dir():
                        for fn in ("server.yml", "server.yaml"):
                            if (cand / fn).exists():
                                server_ymls.add((cand / fn).resolve())

            if image and _is_vuln_ntfy(image):
                findings.append(Finding(
                    rule_id="NTFY-001",
                    severity="critical",
                    title="Vulnerable ntfy version (< v2.22.0) — parseActions RCE",
                    file=str(cf),
                    line=lmap.get(f"{sname}.image", lmap.get(sname, 1)),
                    evidence=f"image: {image}",
                    remediation="Upgrade ntfy to >= v2.22.0 immediately.",
                    cve="CVE-2026-39087 / GHSA-pqhx-w72w-m393",
                ))

            auth_def = (s_env.get("NTFY_AUTH_DEFAULT_ACCESS") or _cmd_flag_value(tokens, "--auth-default-access")).strip().lower()
            if auth_def in ("read-write", "write-only"):
                findings.append(Finding(
                    rule_id="NTFY-002",
                    severity="high",
                    title="Open default topic access (read-write/write-only)",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.NTFY_AUTH_DEFAULT_ACCESS", lmap.get(f"{sname}.command", lmap.get(sname, 1))),
                    evidence=f"auth-default-access={auth_def}",
                    remediation="Set auth-default-access: deny-all.",
                ))

            if is_truthy(s_env.get("NTFY_ENABLE_SIGNUP")) or "--enable-signup" in tokens:
                findings.append(Finding(
                    rule_id="NTFY-003",
                    severity="medium",
                    title="Open self-signup enabled on ntfy server",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.NTFY_ENABLE_SIGNUP", lmap.get(f"{sname}.command", lmap.get(sname, 1))),
                    evidence="enable-signup enabled",
                    remediation="Set NTFY_ENABLE_SIGNUP=false.",
                ))

            base_url = (s_env.get("NTFY_BASE_URL") or _cmd_flag_value(tokens, "--base-url")).strip().lower()
            if base_url.startswith("http://"):
                findings.append(Finding(
                    rule_id="NTFY-004",
                    severity="high",
                    title="Plaintext HTTP base-url configured",
                    file=str(cf),
                    line=lmap.get(f"{sname}.env.NTFY_BASE_URL", lmap.get(f"{sname}.command", lmap.get(sname, 1))),
                    evidence=f"base-url={base_url}",
                    remediation="Use https:// base-url behind TLS termination.",
                ))

            if has_host_network(svc):
                findings.append(Finding(
                    rule_id="NTFY-005",
                    severity="medium",
                    title="ntfy uses network_mode: host",
                    file=str(cf),
                    line=lmap.get(f"{sname}.network_mode", lmap.get(sname, 1)),
                    evidence="network_mode: host",
                    remediation="Bind 127.0.0.1:8080:80 behind a TLS reverse proxy.",
                ))
            for idx, p in enumerate(svc.get("ports") or []):
                host_ip, hp, cp, is_pub = parse_port_entry(p, env_map)
                if is_pub:
                    findings.append(Finding(
                        rule_id="NTFY-005",
                        severity="medium",
                        title=f"ntfy port {cp or hp} exposed on {host_ip}",
                        file=str(cf),
                        line=lmap.get(f"{sname}.port.{idx}", lmap.get(f"{sname}.ports", lmap.get(sname, 1))),
                        evidence=f"port: {p}",
                        remediation="Bind 127.0.0.1:8080:80 behind a TLS reverse proxy.",
                    ))

    for cfg in sorted(server_ymls):
        data = yaml.safe_load(cfg.read_text(encoding="utf-8", errors="ignore")) or {}
        if not isinstance(data, dict):
            continue
        klines = extract_yaml_key_lines(cfg)
        if str(data.get("auth-default-access", "")).strip().lower() in ("read-write", "write-only"):
            findings.append(Finding(
                rule_id="NTFY-002",
                severity="high",
                title="server.yml grants open default access",
                file=str(cfg),
                line=klines.get("auth-default-access", 1),
                evidence=f"auth-default-access: {data.get('auth-default-access')}",
                remediation="Set auth-default-access: deny-all in server.yml.",
            ))
        if is_truthy(data.get("enable-signup")):
            findings.append(Finding(
                rule_id="NTFY-003",
                severity="medium",
                title="server.yml enables open signup",
                file=str(cfg),
                line=klines.get("enable-signup", 1),
                evidence=f"enable-signup: {data.get('enable-signup')}",
                remediation="Set enable-signup: false.",
            ))
        if str(data.get("base-url", "")).strip().lower().startswith("http://"):
            findings.append(Finding(
                rule_id="NTFY-004",
                severity="high",
                title="server.yml uses plaintext http:// base-url",
                file=str(cfg),
                line=klines.get("base-url", 1),
                evidence=f"base-url: {data.get('base-url')}",
                remediation="Use https:// base-url.",
            ))
    return findings
