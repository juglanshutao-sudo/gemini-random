from pathlib import Path
from typing import List
from src.engine import Finding, extract_image_tag, is_floating_or_unverifiable_tag, is_public_port, is_weak_secret, parse_compose_services, parse_env_file, parse_semver

TOOL_NAME = "planka-security-auditor"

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

    matched_svcs = [s for s in services if "planka" in s.image.lower() or "planka" in s.name.lower()]
    for svc in matched_svcs:
        svc_public = False
        if svc.image:
            if is_floating_or_unverifiable_tag(svc.image):
                findings.append(Finding("PLK-001", "HIGH", "Floating or unverifiable PLANKA tag prevents CVE-2026-105835 check", svc.file, svc.image_line, svc.image, "Pin PLANKA to >= 2.2.2"))
            else:
                ver = parse_semver(extract_image_tag(svc.image) or "")
                if ver and (2, 2, 0, 0, 0, ()) <= ver < (2, 2, 2, 0, 1, ()):
                    findings.append(Finding("PLK-001", "CRITICAL", "PLANKA vulnerable to CVE-2026-105835 (2FA TOTP brute-force bypass)", svc.file, svc.image_line, f"image={svc.image} (2.2.0..<2.2.2)", "Upgrade PLANKA to >= 2.2.2", "CVE-2026-105835"))
        for port, ln in svc.ports:
            if is_public_port(port):
                svc_public = True
                findings.append(Finding("PLK-002", "MEDIUM", "PLANKA port exposed publicly", svc.file, ln, f"port={port}", "Bind to 127.0.0.1 behind TLS reverse proxy"))
        env = dict(dotenv)
        for k, (v, ln) in svc.env.items():
            env[k] = (v, ln, svc.file)
        if "SECRET_KEY" in env:
            val, ln, fp = env["SECRET_KEY"]
            if is_weak_secret(val, min_len=32):
                findings.append(Finding("PLK-003", "CRITICAL", "Weak PLANKA SECRET_KEY", fp, ln, f"len={len(val)}", "Generate 64-char hex SECRET_KEY via openssl rand -hex 32"))
        if "BASE_URL" in env and env["BASE_URL"][0].lower().startswith("http://"):
            val, ln, fp = env["BASE_URL"]
            findings.append(Finding("PLK-004", "HIGH", "Non-TLS BASE_URL configured for PLANKA", fp, ln, val, "Use https:// in BASE_URL"))
        if "TRUST_PROXY" in env and env["TRUST_PROXY"][0].lower() in ("true", "1") and svc_public:
            val, ln, fp = env["TRUST_PROXY"]
            findings.append(Finding("PLK-005", "HIGH", "TRUST_PROXY=true with publicly bound PLANKA port allows IP spoofing", fp, ln, f"TRUST_PROXY={val}", "Bind PLANKA port to 127.0.0.1 when TRUST_PROXY=true"))
    return findings
