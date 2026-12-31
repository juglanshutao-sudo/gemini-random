"""FreshRSS offline security audit rules (CVE-2026-151807 NAT64 SSRF, auth_type, unsafe_autologin, TLS)."""
from __future__ import annotations
import re
from pathlib import Path
from typing import List
from src.engine import (
    Finding, is_localhost_url, is_public_port, parse_compose_file, semver_lt, split_image_ref,
)

TOOL_NAME = "freshrss-security-auditor"


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    for p in sorted(target.rglob("*")):
        if not p.is_file():
            continue
        name = p.name.lower()
        if name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
            imgs, ports, _ = parse_compose_file(p)
            for img, ln in imgs:
                repo, tag = split_image_ref(img)
                if "freshrss" in repo.lower():
                    if semver_lt(tag, (1, 30, 1)) is True:
                        findings.append(Finding(
                            "FRSS-001", "MEDIUM", "FreshRSS vulnerable to CVE-2026-151807 (RFC 8215 NAT64 SSRF bypass)",
                            str(p), ln, f"image={img} (< 1.30.1)", "Upgrade FreshRSS to >= 1.30.1.", "CVE-2026-151807"
                        ))
            for ps, ln in ports:
                if is_public_port(ps):
                    findings.append(Finding(
                        "FRSS-002", "MEDIUM", "FreshRSS port bound publicly", str(p), ln,
                        f"port={ps}", "Bind 127.0.0.1:8080:80 behind TLS reverse proxy."
                    ))
        elif name == "config.php":
            with p.open("r", encoding="utf-8", errors="ignore") as f:
                for ln, raw in enumerate(f, 1):
                    s = raw.strip()
                    if s.startswith("//") or s.startswith("#"):
                        continue
                    if re.search(r"""['"]auth_type['"]\s*=>\s*['"]none['"]""", s):
                        findings.append(Finding(
                            "FRSS-003", "CRITICAL", "FreshRSS authentication disabled (auth_type=none)", str(p), ln,
                            s, "Set 'auth_type' => 'form' or 'http_auth'."
                        ))
                    if re.search(r"""['"]unsafe_autologin_enabled['"]\s*=>\s*true""", s, re.I):
                        findings.append(Finding(
                            "FRSS-004", "HIGH", "FreshRSS unsafe_autologin_enabled is true", str(p), ln,
                            s, "Disable unsafe_autologin_enabled in config.php."
                        ))
                    m_url = re.search(r"""['"]base_url['"]\s*=>\s*['"](http://[^'"]+)['"]""", s, re.I)
                    if m_url and not is_localhost_url(m_url.group(1)):
                        findings.append(Finding(
                            "FRSS-005", "HIGH", "Non-TLS base_url configured for FreshRSS", str(p), ln,
                            m_url.group(1), "Use https:// for public base_url."
                        ))
    return findings
