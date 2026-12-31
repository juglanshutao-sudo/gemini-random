import re
from pathlib import Path
from typing import List
from src.engine import Finding, is_floating_tag, is_public_port, is_weak_secret, parse_compose_basic, parse_env_file, parse_semver

TOOL_NAME = "siyuan-security-auditor"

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
            imgs, ports, env_vars, cmds = parse_compose_basic(p)
            for k, v in env_vars.items():
                env_all[k] = (v[0], v[1], str(p))
            for img, ln in imgs:
                if "siyuan" in img.lower():
                    if is_floating_tag(img):
                        findings.append(Finding("SY-001", "HIGH", "Floating SiYuan tag prevents CVE-2026-68587/147624 check", str(p), ln, img, "Pin SiYuan to >= v3.8.12"))
                    else:
                        ver = parse_semver(img.rsplit(":", 1)[-1])
                        if ver and ver < (3, 7, 3, 0):
                            findings.append(Finding("SY-001", "CRITICAL", "SiYuan vulnerable to CVE-2026-68587 (Unauthenticated publish-disabled DOM disclosure)", str(p), ln, f"image={img} (< 3.7.3)", "Upgrade SiYuan to >= 3.8.12", "CVE-2026-68587"))
                        elif ver and (3, 7, 4, 0) <= ver < (3, 8, 12, 0):
                            findings.append(Finding("SY-002", "MEDIUM", "SiYuan vulnerable to CVE-2026-147624 (Published tag ordering info disclosure)", str(p), ln, f"image={img} (< 3.8.12)", "Upgrade SiYuan to >= 3.8.12", "CVE-2026-147624"))
            for port, ln in ports:
                if is_public_port(port):
                    findings.append(Finding("SY-003", "MEDIUM", "SiYuan port exposed publicly", str(p), ln, f"port={port}", "Bind to 127.0.0.1 behind TLS reverse proxy"))
            for cmd, ln in cmds:
                m = re.search(r"--accessAuthCode(?:=|\s+)([^\s'\"]+)", cmd)
                if m and is_weak_secret(m.group(1), min_len=16):
                    findings.append(Finding("SY-004", "CRITICAL", "Weak SiYuan --accessAuthCode", str(p), ln, f"len={len(m.group(1))}", "Use >= 16-char high-entropy accessAuthCode"))
    if "SIYUAN_ACCESS_AUTH_CODE" in env_all:
        val, ln, fp = env_all["SIYUAN_ACCESS_AUTH_CODE"]
        if is_weak_secret(val, min_len=16):
            findings.append(Finding("SY-004", "CRITICAL", "Weak SIYUAN_ACCESS_AUTH_CODE", fp, ln, f"len={len(val)}", "Use >= 16-char high-entropy auth code"))
    if "SIYUAN_OIDC_ALLOW_ALL" in env_all and env_all["SIYUAN_OIDC_ALLOW_ALL"][0].lower() in ("true", "1", "yes"):
        val, ln, fp = env_all["SIYUAN_OIDC_ALLOW_ALL"]
        findings.append(Finding("SY-005", "HIGH", "SIYUAN_OIDC_ALLOW_ALL=true grants admin to all OIDC users", fp, ln, f"SIYUAN_OIDC_ALLOW_ALL={val}", "Disable SIYUAN_OIDC_ALLOW_ALL and configure SIYUAN_OIDC_CLAIM_RULES"))
    return findings
