from pathlib import Path
from typing import List
from src.engine import Finding, is_floating_tag, is_public_port, is_weak_secret, parse_compose_basic, parse_env_file, parse_semver

TOOL_NAME = "openproject-security-auditor"

def audit_directory(root: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_all = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        name = p.name.lower()
        if name == ".env" or name.endswith(".env"):
            for k, v in parse_env_file(p).items():
                env_all[k] = (v[0], v[1], str(p))
        elif name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
            imgs, ports, env_vars, _ = parse_compose_basic(p)
            for k, v in env_vars.items():
                env_all[k] = (v[0], v[1], str(p))
            for img, ln in imgs:
                if "openproject" in img.lower():
                    if is_floating_tag(img):
                        findings.append(Finding("OP-001", "HIGH", "Floating OpenProject image tag prevents CVE-2026-52785 check", str(p), ln, img, "Pin OpenProject to >= 17.3.3 or >= 17.4.1"))
                    else:
                        ver = parse_semver(img.rsplit(":", 1)[-1])
                        if ver and (ver < (17, 3, 3, 0) or ((17, 4, 0, 0) <= ver < (17, 4, 1, 0))):
                            findings.append(Finding("OP-001", "CRITICAL", "OpenProject vulnerable to CVE-2026-52785 (SQL Injection in baseline timestamps)", str(p), ln, f"image={img}", "Upgrade OpenProject to >= 17.3.3 or >= 17.4.1", "CVE-2026-52785"))
            for port, ln in ports:
                if is_public_port(port):
                    findings.append(Finding("OP-002", "MEDIUM", "OpenProject port exposed publicly", str(p), ln, f"port={port}", "Bind to 127.0.0.1 behind TLS reverse proxy"))
    for key in ("OPENPROJECT_SECRET_KEY_BASE", "SECRET_KEY_BASE"):
        if key in env_all:
            val, ln, fp = env_all[key]
            if is_weak_secret(val, min_len=32):
                findings.append(Finding("OP-003", "CRITICAL", f"Weak {key}", fp, ln, f"len={len(val)}", "Generate >= 64-char random hex secret"))
    if "OPENPROJECT_HTTPS" in env_all and env_all["OPENPROJECT_HTTPS"][0].lower() in ("false", "0", "no"):
        val, ln, fp = env_all["OPENPROJECT_HTTPS"]
        findings.append(Finding("OP-004", "HIGH", "OpenProject HTTPS disabled (OPENPROJECT_HTTPS=false)", fp, ln, f"OPENPROJECT_HTTPS={val}", "Enable OPENPROJECT_HTTPS=true"))
    if "OPENPROJECT_HSTS" in env_all and env_all["OPENPROJECT_HSTS"][0].lower() in ("false", "0", "no"):
        val, ln, fp = env_all["OPENPROJECT_HSTS"]
        findings.append(Finding("OP-005", "MEDIUM", "OpenProject HSTS disabled", fp, ln, f"OPENPROJECT_HSTS={val}", "Set OPENPROJECT_HSTS=true"))
    return findings
