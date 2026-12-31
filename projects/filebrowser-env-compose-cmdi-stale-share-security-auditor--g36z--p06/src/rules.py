from pathlib import Path
from typing import List
from src.engine import Finding, extract_image_tag, is_floating_or_unverifiable_tag, is_public_port, parse_compose_services, parse_env_file, parse_semver

TOOL_NAME = "filebrowser-security-auditor"

def audit_directory(root: Path) -> List[Finding]:
    findings: List[Finding] = []
    dotenv = {}
    services = []
    for p in sorted(root.rglob("*")):
        if not p.is_file(): continue
        name = p.name.lower()
        if name == ".env" or name.endswith(".env"):
            for k, v in parse_env_file(p).items():
                dotenv[k] = (v[0], v[1], str(p))
        elif name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
            services.extend(parse_compose_services(p))

    matched_svcs = [s for s in services if "filebrowser" in s.image.lower() or "filebrowser" in s.name.lower()]
    for svc in matched_svcs:
        if svc.image:
            if is_floating_or_unverifiable_tag(svc.image):
                findings.append(Finding("FB-001", "HIGH", "Floating or unverifiable FileBrowser tag prevents CVE verification", svc.file, svc.image_line, svc.image, "Pin FileBrowser to patched version > 2.63.23"))
            else:
                ver = parse_semver(extract_image_tag(svc.image) or "")
                if ver and ver < (2, 33, 8, 0, 1, ()):
                    findings.append(Finding("FB-001", "CRITICAL", "FileBrowser vulnerable to CVE-2026-54090 (Shell allowlist command injection)", svc.file, svc.image_line, f"image={svc.image} (< 2.33.8)", "Upgrade FileBrowser >= 2.33.8 and disable shell", "CVE-2026-54090"))
                if ver and ver <= (2, 63, 23, 0, 1, ()):
                    findings.append(Finding("FB-002", "MEDIUM", "FileBrowser vulnerable to CVE-2026-82237 (Stale share disclosure after rename)", svc.file, svc.image_line, f"image={svc.image} (<= 2.63.23)", "Upgrade FileBrowser beyond 2.63.23 or restrict shares", "CVE-2026-82237"))
        for port, ln in svc.ports:
            if is_public_port(port):
                findings.append(Finding("FB-003", "MEDIUM", "FileBrowser port exposed publicly", svc.file, ln, f"port={port}", "Bind to 127.0.0.1 behind reverse proxy"))
        for tok, ln in svc.cmd_tokens:
            if tok.lower() == "--noauth" or tok.lower().startswith("--noauth="):
                findings.append(Finding("FB-004", "CRITICAL", "FileBrowser authentication disabled via --noauth", svc.file, ln, tok, "Remove --noauth flag"))
        env = dict(dotenv)
        for k, (v, ln) in svc.env.items():
            env[k] = (v, ln, svc.file)
        if "FB_NOAUTH" in env and env["FB_NOAUTH"][0].lower() in ("true", "1", "yes"):
            val, ln, fp = env["FB_NOAUTH"]
            findings.append(Finding("FB-004", "CRITICAL", "FileBrowser authentication disabled (FB_NOAUTH=true)", fp, ln, f"FB_NOAUTH={val}", "Set FB_NOAUTH=false"))
        if "FB_SHELL" in env and env["FB_SHELL"][0].strip():
            val, ln, fp = env["FB_SHELL"]
            findings.append(Finding("FB-005", "HIGH", "Shell interpreter enabled in FileBrowser (FB_SHELL)", fp, ln, f"FB_SHELL={val}", "Unset FB_SHELL to prevent shell injection"))
    return findings
