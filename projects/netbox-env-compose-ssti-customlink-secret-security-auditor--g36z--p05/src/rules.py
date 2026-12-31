from pathlib import Path
from typing import List
from src.engine import Finding, extract_image_tag, is_floating_or_unverifiable_tag, is_public_port, is_weak_secret, parse_compose_services, parse_env_file, parse_semver

TOOL_NAME = "netbox-security-auditor"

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

    matched_svcs = [s for s in services if "netbox" in s.image.lower() or "netbox" in s.name.lower()]
    for svc in matched_svcs:
        if svc.image:
            if is_floating_or_unverifiable_tag(svc.image):
                findings.append(Finding("NBX-001", "HIGH", "Floating or unverifiable NetBox image tag prevents CVE-2026-104073 verification", svc.file, svc.image_line, svc.image, "Pin NetBox image to >= v4.7.0"))
            else:
                ver = parse_semver(extract_image_tag(svc.image) or "")
                if ver and (2, 9, 5, 0, 1, ()) <= ver < (4, 7, 0, 0, 1, ()):
                    findings.append(Finding("NBX-001", "CRITICAL", "NetBox vulnerable to CVE-2026-104073 (Custom Links SSTI session hijacking)", svc.file, svc.image_line, f"image={svc.image} (2.9.5 <= v < 4.7.0)", "Upgrade NetBox to >= 4.7.0", "CVE-2026-104073"))
        for port, ln in svc.ports:
            if is_public_port(port):
                findings.append(Finding("NBX-002", "MEDIUM", "NetBox port exposed publicly", svc.file, ln, f"port={port}", "Bind to 127.0.0.1 behind TLS reverse proxy"))
        env = dict(dotenv)
        for k, (v, ln) in svc.env.items():
            env[k] = (v, ln, svc.file)
        if "SECRET_KEY" in env:
            val, ln, fp = env["SECRET_KEY"]
            if is_weak_secret(val, min_len=50):
                findings.append(Finding("NBX-003", "CRITICAL", "Weak or short NetBox SECRET_KEY (< 50 chars)", fp, ln, f"len={len(val)}", "Generate >= 50-char high-entropy SECRET_KEY"))
        if "DEBUG" in env and env["DEBUG"][0].lower() in ("true", "1", "yes"):
            val, ln, fp = env["DEBUG"]
            findings.append(Finding("NBX-004", "HIGH", "NetBox DEBUG mode enabled in production", fp, ln, f"DEBUG={val}", "Set DEBUG=False"))
        if "ALLOWED_HOSTS" in env and "*" in env["ALLOWED_HOSTS"][0]:
            val, ln, fp = env["ALLOWED_HOSTS"]
            findings.append(Finding("NBX-005", "HIGH", "Wildcard ALLOWED_HOSTS configured", fp, ln, f"ALLOWED_HOSTS={val}", "Restrict ALLOWED_HOSTS to explicit hostnames"))
    return findings
