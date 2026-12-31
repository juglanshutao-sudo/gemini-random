from pathlib import Path
from typing import List
from src.engine import Finding, is_floating_tag, is_public_port, is_weak_secret, parse_compose_basic, parse_env_file, parse_semver

TOOL_NAME = "netbox-security-auditor"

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
                if "netbox" in img.lower():
                    if is_floating_tag(img):
                        findings.append(Finding("NBX-001", "HIGH", "Floating NetBox image tag prevents CVE-2026-104073 verification", str(p), ln, img, "Pin NetBox image to >= v4.7.0"))
                    else:
                        tag = img.rsplit(":", 1)[-1]
                        ver = parse_semver(tag)
                        if ver and (2, 9, 5, 0) <= ver < (4, 7, 0, 0):
                            findings.append(Finding("NBX-001", "CRITICAL", "NetBox vulnerable to CVE-2026-104073 (Custom Links SSTI session hijacking)", str(p), ln, f"image={img} (2.9.5 <= v < 4.7.0)", "Upgrade NetBox to >= 4.7.0", "CVE-2026-104073"))
            for port, ln in ports:
                if is_public_port(port):
                    findings.append(Finding("NBX-002", "MEDIUM", "NetBox port exposed publicly", str(p), ln, f"port={port}", "Bind to 127.0.0.1 behind TLS reverse proxy"))
    if "SECRET_KEY" in env_all:
        val, ln, fp = env_all["SECRET_KEY"]
        if is_weak_secret(val, min_len=50):
            findings.append(Finding("NBX-003", "CRITICAL", "Weak or short NetBox SECRET_KEY (< 50 chars)", fp, ln, f"len={len(val)}", "Generate >= 50-char high-entropy SECRET_KEY"))
    if "DEBUG" in env_all and env_all["DEBUG"][0].lower() in ("true", "1", "yes"):
        val, ln, fp = env_all["DEBUG"]
        findings.append(Finding("NBX-004", "HIGH", "NetBox DEBUG mode enabled in production", fp, ln, f"DEBUG={val}", "Set DEBUG=False"))
    if "ALLOWED_HOSTS" in env_all and "*" in env_all["ALLOWED_HOSTS"][0]:
        val, ln, fp = env_all["ALLOWED_HOSTS"]
        findings.append(Finding("NBX-005", "HIGH", "Wildcard ALLOWED_HOSTS configured", fp, ln, f"ALLOWED_HOSTS={val}", "Restrict ALLOWED_HOSTS to explicit hostnames"))
    return findings
