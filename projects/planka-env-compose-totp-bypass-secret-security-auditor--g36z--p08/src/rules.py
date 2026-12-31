from pathlib import Path
from typing import List
from src.engine import Finding, is_floating_tag, is_public_port, is_weak_secret, parse_compose_basic, parse_env_file, parse_semver

TOOL_NAME = "planka-security-auditor"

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
                if "planka" in img.lower():
                    if is_floating_tag(img):
                        findings.append(Finding("PLK-001", "HIGH", "Floating PLANKA tag prevents CVE-2026-105835 check", str(p), ln, img, "Pin PLANKA to >= 2.2.2"))
                    else:
                        ver = parse_semver(img.rsplit(":", 1)[-1])
                        if ver and (2, 2, 0, 0) <= ver <= (2, 2, 1, 0):
                            findings.append(Finding("PLK-001", "CRITICAL", "PLANKA vulnerable to CVE-2026-105835 (2FA TOTP brute-force bypass)", str(p), ln, f"image={img} (2.2.0..2.2.1)", "Upgrade PLANKA to >= 2.2.2", "CVE-2026-105835"))
            for port, ln in ports:
                if is_public_port(port):
                    findings.append(Finding("PLK-002", "MEDIUM", "PLANKA port exposed publicly", str(p), ln, f"port={port}", "Bind to 127.0.0.1 behind TLS reverse proxy"))
    if "SECRET_KEY" in env_all:
        val, ln, fp = env_all["SECRET_KEY"]
        if is_weak_secret(val, min_len=32):
            findings.append(Finding("PLK-003", "CRITICAL", "Weak PLANKA SECRET_KEY", fp, ln, f"len={len(val)}", "Generate 64-char hex SECRET_KEY via openssl rand -hex 32"))
    if "BASE_URL" in env_all and env_all["BASE_URL"][0].lower().startswith("http://"):
        val, ln, fp = env_all["BASE_URL"]
        findings.append(Finding("PLK-004", "HIGH", "Non-TLS BASE_URL configured for PLANKA", fp, ln, val, "Use https:// in BASE_URL"))
    if "TRUST_PROXY" in env_all and env_all["TRUST_PROXY"][0].lower() in ("true", "1") and any(f.rule_id == "PLK-002" for f in findings):
        val, ln, fp = env_all["TRUST_PROXY"]
        findings.append(Finding("PLK-005", "HIGH", "TRUST_PROXY=true with publicly bound port allows IP spoofing", fp, ln, f"TRUST_PROXY={val}", "Bind port to 127.0.0.1 when TRUST_PROXY=true"))
    return findings
