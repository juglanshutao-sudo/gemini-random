"""HedgeDoc offline security audit rules (V2: unpinned tag detection + long-syntax ports)."""
from __future__ import annotations
from pathlib import Path
from typing import Dict, List, Tuple
from src.engine import (
    Finding, is_floating_tag, is_public_port, is_weak_secret, parse_compose_file, parse_env_file,
    semver_lt, split_image_ref,
)

TOOL_NAME = "hedgedoc-security-auditor"


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for p in sorted(target.rglob("*")):
        if not p.is_file():
            continue
        name = p.name.lower()
        if name == ".env" or name.endswith(".env"):
            for k, (v, ln) in parse_env_file(p).items():
                env_map[k] = (v, ln, str(p))
        elif name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
            imgs, ports, ienv = parse_compose_file(p)
            for k, (v, ln) in ienv.items():
                env_map[k] = (v, ln, str(p))
            for img, ln in imgs:
                repo, tag, has_dig = split_image_ref(img)
                if "hedgedoc" in repo.lower():
                    if is_floating_tag(tag, has_dig):
                        findings.append(Finding(
                            "HDOC-000", "MEDIUM", "Unpinned/floating HedgeDoc image tag", str(p), ln,
                            f"image={img}", "Pin HedgeDoc to >= 1.12.1 (or immutable @sha256 digest).", "CVE-2026-134794"
                        ))
                    else:
                        if semver_lt(tag, (1, 11, 1)) is True:
                            findings.append(Finding(
                                "HDOC-001", "MEDIUM", "HedgeDoc vulnerable to CVE-2026-102927 (WebSocket permission validation)",
                                str(p), ln, f"image={img} (< 1.11.1)", "Upgrade HedgeDoc to >= 1.12.1.", "CVE-2026-102927"
                            ))
                        if semver_lt(tag, (1, 12, 1)) is True:
                            findings.append(Finding(
                                "HDOC-002", "HIGH", "HedgeDoc vulnerable to CVE-2026-134794 (Prototype Pollution)",
                                str(p), ln, f"image={img} (< 1.12.1)", "Upgrade HedgeDoc to >= 1.12.1.", "CVE-2026-134794"
                            ))
            for ps, ln in ports:
                if is_public_port(ps):
                    findings.append(Finding(
                        "HDOC-003", "MEDIUM", "HedgeDoc port exposed publicly", str(p), ln,
                        f"port={ps}", "Bind 127.0.0.1:3000:3000 behind TLS reverse proxy."
                    ))
    sec = env_map.get("CMD_SESSION_SECRET")
    if sec and is_weak_secret(sec[0]):
        findings.append(Finding(
            "HDOC-004", "CRITICAL", "Weak or short CMD_SESSION_SECRET", sec[2], sec[1],
            f"len={len(sec[0])}", "Generate a >=32-byte cryptographically random session secret."
        ))
    anon = env_map.get("CMD_ALLOW_ANONYMOUS")
    if anon and anon[0].lower() in ("true", "1", "yes"):
        findings.append(Finding(
            "HDOC-005", "MEDIUM", "Anonymous note creation enabled (CMD_ALLOW_ANONYMOUS=true)", anon[2], anon[1],
            f"CMD_ALLOW_ANONYMOUS={anon[0]}", "Set CMD_ALLOW_ANONYMOUS=false on private deployments."
        ))
    ssl = env_map.get("CMD_PROTOCOL_USESSL")
    if ssl and ssl[0].lower() in ("false", "0", "no"):
        findings.append(Finding(
            "HDOC-006", "HIGH", "HTTPS disabled (CMD_PROTOCOL_USESSL=false)", ssl[2], ssl[1],
            f"CMD_PROTOCOL_USESSL={ssl[0]}", "Enable CMD_PROTOCOL_USESSL=true behind HTTPS."
        ))
    return findings
