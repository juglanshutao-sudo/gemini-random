from pathlib import Path
from typing import List
from src.engine import Finding, extract_image_tag, is_floating_or_unverifiable_tag, is_public_port, is_weak_secret, parse_compose_services, parse_env_file, parse_semver

TOOL_NAME = "siyuan-security-auditor"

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

    matched_svcs = [s for s in services if "siyuan" in s.image.lower() or "siyuan" in s.name.lower()]
    for svc in matched_svcs:
        if svc.image:
            if is_floating_or_unverifiable_tag(svc.image):
                findings.append(Finding("SY-001", "HIGH", "Floating or unverifiable SiYuan tag prevents CVE-2026-68587/147624 check", svc.file, svc.image_line, svc.image, "Pin SiYuan to >= v3.8.12"))
            else:
                ver = parse_semver(extract_image_tag(svc.image) or "")
                if ver and ver < (3, 7, 3, 0, 1, ()):
                    findings.append(Finding("SY-001", "CRITICAL", "SiYuan vulnerable to CVE-2026-68587 (Unauthenticated publish-disabled DOM disclosure)", svc.file, svc.image_line, f"image={svc.image} (< 3.7.3)", "Upgrade SiYuan to >= 3.8.12", "CVE-2026-68587"))
                elif ver and ver < (3, 8, 12, 0, 1, ()):
                    findings.append(Finding("SY-002", "MEDIUM", "SiYuan vulnerable to CVE-2026-147624 (Published tag ordering info disclosure)", svc.file, svc.image_line, f"image={svc.image} (< 3.8.12)", "Upgrade SiYuan to >= 3.8.12", "CVE-2026-147624"))
        for port, ln in svc.ports:
            if is_public_port(port):
                findings.append(Finding("SY-003", "MEDIUM", "SiYuan port exposed publicly", svc.file, ln, f"port={port}", "Bind to 127.0.0.1 behind TLS reverse proxy"))
        toks = svc.cmd_tokens
        for i, (tok, ln) in enumerate(toks):
            code = None
            if tok.startswith("--accessAuthCode="):
                code = tok.split("=", 1)[1]
            elif tok == "--accessAuthCode" and i + 1 < len(toks):
                code = toks[i + 1][0]
            if code is not None and is_weak_secret(code, min_len=16):
                findings.append(Finding("SY-004", "CRITICAL", "Weak SiYuan --accessAuthCode", svc.file, ln, f"len={len(code)}", "Use >= 16-char high-entropy accessAuthCode"))
        env = dict(dotenv)
        for k, (v, ln) in svc.env.items():
            env[k] = (v, ln, svc.file)
        if "SIYUAN_ACCESS_AUTH_CODE" in env:
            val, ln, fp = env["SIYUAN_ACCESS_AUTH_CODE"]
            if is_weak_secret(val, min_len=16):
                findings.append(Finding("SY-004", "CRITICAL", "Weak SIYUAN_ACCESS_AUTH_CODE", fp, ln, f"len={len(val)}", "Use >= 16-char high-entropy auth code"))
        if "SIYUAN_OIDC_ALLOW_ALL" in env and env["SIYUAN_OIDC_ALLOW_ALL"][0].lower() in ("true", "1", "yes"):
            val, ln, fp = env["SIYUAN_OIDC_ALLOW_ALL"]
            findings.append(Finding("SY-005", "HIGH", "SIYUAN_OIDC_ALLOW_ALL=true grants admin to all OIDC users", fp, ln, f"SIYUAN_OIDC_ALLOW_ALL={val}", "Disable SIYUAN_OIDC_ALLOW_ALL and configure SIYUAN_OIDC_CLAIM_RULES"))
    return findings
