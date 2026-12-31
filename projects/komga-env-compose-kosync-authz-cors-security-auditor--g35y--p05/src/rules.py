"""Komga offline security audit rules (CVE-2026-151098 KOReader Sync API authz, CORS, ports, TLS)."""
from __future__ import annotations
import re
from pathlib import Path
from typing import Dict, List, Tuple
from src.engine import (
    Finding, is_public_port, parse_compose_file, parse_env_file, semver_lt, split_image_ref, strip_yaml_comment,
)

TOOL_NAME = "komga-security-auditor"


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_map: Dict[str, Tuple[str, int, str]] = {}
    for p in sorted(target.rglob("*")):
        if not p.is_file():
            continue
        name = p.name.lower()
        if name == ".env" or name.endswith(".env"):
            for k, (v, ln) in parse_env_file(p).items():
                env_map[k] = (v, ln, str(p))
        elif name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
            imgs, ports, ienv = parse_compose_file(p)
            for k, (v, ln) in ienv.items():
                env_map[k] = (v, ln, str(p))
            for img, ln in imgs:
                repo, tag = split_image_ref(img)
                if "komga" in repo.lower():
                    if tag in ("latest", "master", "nightly"):
                        findings.append(Finding(
                            "KOMGA-001", "MEDIUM", "Unpinned Komga image tag", str(p), ln,
                            f"image={img}", "Pin Komga to a fixed patched release (> 1.30.3).", "CVE-2026-151098"
                        ))
                    else:
                        lt = semver_lt(tag, (1, 30, 4))
                        if lt is True:
                            findings.append(Finding(
                                "KOMGA-002", "HIGH", "Komga vulnerable to CVE-2026-151098 (KOReader Sync missing authz)",
                                str(p), ln, f"image={img} (<= 1.30.3)",
                                "Upgrade Komga beyond 1.30.3 and restrict KOReader Sync API access.", "CVE-2026-151098"
                            ))
            for ps, ln in ports:
                if is_public_port(ps):
                    findings.append(Finding(
                        "KOMGA-003", "MEDIUM", "Komga port bound publicly on 0.0.0.0/[::]", str(p), ln,
                        f"port={ps}", "Bind to 127.0.0.1:25600:25600 behind a TLS reverse proxy."
                    ))
        elif name in ("application.yml", "application.yaml"):
            with p.open("r", encoding="utf-8", errors="ignore") as f:
                for ln, raw in enumerate(f, 1):
                    s = strip_yaml_comment(raw).strip()
                    if re.search(r"allowed-origins\s*:\s*.*\*", s, re.I):
                        findings.append(Finding(
                            "KOMGA-004", "HIGH", "Wildcard CORS allowed-origins in application.yml", str(p), ln,
                            s, "Restrict komga.cors.allowed-origins to explicit trusted origins."
                        ))
                    if re.search(r"""remember-me.*key\s*:\s*["']?(changeme|secret|komga|test)["']?$""", s, re.I):
                        findings.append(Finding(
                            "KOMGA-005", "HIGH", "Weak remember-me signing key in application.yml", str(p), ln,
                            s, "Use a random >=32-byte remember-me key."
                        ))
    cors_val = env_map.get("KOMGA_CORS_ALLOWED_ORIGINS")
    if cors_val and "*" in cors_val[0]:
        findings.append(Finding(
            "KOMGA-004", "HIGH", "Wildcard CORS allowed-origins in environment", cors_val[2], cors_val[1],
            f"KOMGA_CORS_ALLOWED_ORIGINS={cors_val[0]}", "Set explicit trusted origins instead of '*'."
        ))
    rem_key = env_map.get("KOMGA_REMEMBERME_KEY")
    if rem_key and len(rem_key[0].strip()) < 24:
        findings.append(Finding(
            "KOMGA-005", "HIGH", "Short or weak KOMGA_REMEMBERME_KEY", rem_key[2], rem_key[1],
            f"len={len(rem_key[0].strip())}", "Use a >=32-character cryptographically random remember-me key."
        ))
    return findings
