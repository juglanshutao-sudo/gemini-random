from pathlib import Path
from typing import List
from src.engine import Finding, is_floating_tag, is_public_port, parse_compose_basic, parse_env_file, parse_semver

TOOL_NAME = "filebrowser-security-auditor"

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
                if "filebrowser" in img.lower():
                    if is_floating_tag(img):
                        findings.append(Finding("FB-001", "HIGH", "Floating FileBrowser tag prevents CVE verification", str(p), ln, img, "Pin FileBrowser to patched version > 2.63.23"))
                    else:
                        ver = parse_semver(img.rsplit(":", 1)[-1])
                        if ver and ver < (2, 33, 8, 0):
                            findings.append(Finding("FB-001", "CRITICAL", "FileBrowser vulnerable to CVE-2026-54090 (Shell allowlist command injection)", str(p), ln, f"image={img} (< 2.33.8)", "Upgrade FileBrowser >= 2.33.8 and disable shell", "CVE-2026-54090"))
                        if ver and ver <= (2, 63, 23, 0):
                            findings.append(Finding("FB-002", "MEDIUM", "FileBrowser vulnerable to CVE-2026-82237 (Stale share disclosure after rename)", str(p), ln, f"image={img} (<= 2.63.23)", "Upgrade FileBrowser beyond 2.63.23 or restrict shares", "CVE-2026-82237"))
            for port, ln in ports:
                if is_public_port(port):
                    findings.append(Finding("FB-003", "MEDIUM", "FileBrowser port exposed publicly", str(p), ln, f"port={port}", "Bind to 127.0.0.1 behind reverse proxy"))
            for cmd, ln in cmds:
                if "--noauth" in cmd.lower():
                    findings.append(Finding("FB-004", "CRITICAL", "FileBrowser authentication disabled via --noauth", str(p), ln, cmd, "Remove --noauth flag"))
    if "FB_NOAUTH" in env_all and env_all["FB_NOAUTH"][0].lower() in ("true", "1", "yes"):
        val, ln, fp = env_all["FB_NOAUTH"]
        findings.append(Finding("FB-004", "CRITICAL", "FileBrowser authentication disabled (FB_NOAUTH=true)", fp, ln, f"FB_NOAUTH={val}", "Set FB_NOAUTH=false"))
    if "FB_SHELL" in env_all and env_all["FB_SHELL"][0].strip():
        val, ln, fp = env_all["FB_SHELL"]
        findings.append(Finding("FB-005", "HIGH", "Shell interpreter enabled in FileBrowser (FB_SHELL)", fp, ln, f"FB_SHELL={val}", "Unset FB_SHELL to prevent shell injection"))
    return findings
