from pathlib import Path
from typing import List
from src.engine import Finding, extract_image_tag, is_floating_or_unverifiable_tag, is_public_port, is_weak_secret, parse_compose_services, parse_env_file, parse_semver

TOOL_NAME = "openproject-security-auditor"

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

    matched_svcs = [s for s in services if "openproject" in s.image.lower() or "openproject" in s.name.lower()]
    for svc in matched_svcs:
        if svc.image:
            if is_floating_or_unverifiable_tag(svc.image):
                findings.append(Finding("OP-001", "HIGH", "Floating or unverifiable OpenProject image tag prevents CVE-2026-52785 check", svc.file, svc.image_line, svc.image, "Pin OpenProject to >= 17.3.3 or >= 17.4.1"))
            else:
                ver = parse_semver(extract_image_tag(svc.image) or "")
                if ver and (ver < (17, 3, 3, 0, 1, ()) or ((17, 4, 0, 0, 0, ()) <= ver < (17, 4, 1, 0, 1, ()))):
                    findings.append(Finding("OP-001", "CRITICAL", "OpenProject vulnerable to CVE-2026-52785 (SQL Injection in baseline timestamps)", svc.file, svc.image_line, f"image={svc.image}", "Upgrade OpenProject to >= 17.3.3 or >= 17.4.1", "CVE-2026-52785"))
        for port, ln in svc.ports:
            if is_public_port(port):
                findings.append(Finding("OP-002", "MEDIUM", "OpenProject port exposed publicly", svc.file, ln, f"port={port}", "Bind to 127.0.0.1 behind TLS reverse proxy"))
        env = dict(dotenv)
        for k, (v, ln) in svc.env.items():
            env[k] = (v, ln, svc.file)
        for key in ("OPENPROJECT_SECRET_KEY_BASE", "SECRET_KEY_BASE"):
            if key in env:
                val, ln, fp = env[key]
                if is_weak_secret(val, min_len=32):
                    findings.append(Finding("OP-003", "CRITICAL", f"Weak {key}", fp, ln, f"len={len(val)}", "Generate >= 64-char random hex secret"))
        if "OPENPROJECT_HTTPS" in env and env["OPENPROJECT_HTTPS"][0].lower() in ("false", "0", "no"):
            val, ln, fp = env["OPENPROJECT_HTTPS"]
            findings.append(Finding("OP-004", "HIGH", "OpenProject HTTPS disabled (OPENPROJECT_HTTPS=false)", fp, ln, f"OPENPROJECT_HTTPS={val}", "Enable OPENPROJECT_HTTPS=true"))
        if "OPENPROJECT_HSTS" in env and env["OPENPROJECT_HSTS"][0].lower() in ("false", "0", "no"):
            val, ln, fp = env["OPENPROJECT_HSTS"]
            findings.append(Finding("OP-005", "MEDIUM", "OpenProject HSTS disabled", fp, ln, f"OPENPROJECT_HSTS={val}", "Set OPENPROJECT_HSTS=true"))
    return findings
