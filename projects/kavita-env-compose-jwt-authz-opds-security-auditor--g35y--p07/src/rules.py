"""Kavita offline security audit rules (V2: floating tag, case-insensitive TokenKey, real line, env override)."""
from __future__ import annotations
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple
from src.engine import (
    Finding, is_floating_tag, is_public_port, is_weak_secret, parse_compose_file, parse_env_file,
    semver_lt, split_image_ref,
)

TOOL_NAME = "kavita-security-auditor"


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_map: Dict[str, Tuple[str, int, str]] = {}
    app_settings_files: List[Path] = []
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
                repo, tag, has_dig = split_image_ref(img)
                if "kavita" in repo.lower():
                    if is_floating_tag(tag, has_dig):
                        findings.append(Finding(
                            "KAV-000", "MEDIUM", "Unpinned/floating Kavita image tag", str(p), ln,
                            f"image={img}", "Pin Kavita to a patched release (> 0.9.1.4).", "CVE-2026-150222"
                        ))
                    elif semver_lt(tag, (0, 9, 1, 5)) is True:
                        findings.append(Finding(
                            "KAV-001", "HIGH", "Kavita vulnerable to CVE-2026-110223 (SSRF/Server-side flaw)",
                            str(p), ln, f"image={img} (<= 0.9.1.4)", "Upgrade Kavita beyond 0.9.1.4.", "CVE-2026-110223"
                        ))
                        findings.append(Finding(
                            "KAV-002", "HIGH", "Kavita vulnerable to CVE-2026-150222 (Missing Authorization)",
                            str(p), ln, f"image={img} (<= 0.9.1.4)", "Upgrade Kavita beyond 0.9.1.4.", "CVE-2026-150222"
                        ))
            for ps, ln in ports:
                if is_public_port(ps):
                    findings.append(Finding(
                        "KAV-003", "MEDIUM", "Kavita port exposed on 0.0.0.0/[::]", str(p), ln,
                        f"port={ps}", "Bind 127.0.0.1:5000:5000 behind TLS reverse proxy."
                    ))
        elif name == "appsettings.json":
            app_settings_files.append(p)

    tok_env = env_map.get("TOKEN_KEY")
    has_strong_env_tok = bool(tok_env and not is_weak_secret(tok_env[0]))
    if tok_env and is_weak_secret(tok_env[0]):
        findings.append(Finding(
            "KAV-004", "CRITICAL", "Weak TOKEN_KEY in environment", tok_env[2], tok_env[1],
            f"len={len(tok_env[0])}", "Set a >=64-char cryptographically random TOKEN_KEY."
        ))
    for p in app_settings_files:
        raw_text = p.read_text(encoding="utf-8", errors="ignore")
        try:
            cfg = json.loads(raw_text)
        except Exception:
            continue
        if not isinstance(cfg, dict):
            continue
        lower_map = {k.lower(): v for k, v in cfg.items()}
        if "tokenkey" not in lower_map:
            if not has_strong_env_tok:
                findings.append(Finding(
                    "KAV-004", "CRITICAL", "Missing TokenKey in appsettings.json (and no strong TOKEN_KEY env)", str(p), 1,
                    "TokenKey absent", "Configure a >=64-char random TokenKey."
                ))
        else:
            tok = str(lower_map["tokenkey"])
            if is_weak_secret(tok):
                ln = 1
                for idx, line in enumerate(raw_text.splitlines(), 1):
                    if re.search(r'"tokenkey"\s*:', line, re.I):
                        ln = idx; break
                findings.append(Finding(
                    "KAV-004", "CRITICAL", "Weak or default JWT TokenKey in appsettings.json", str(p), ln,
                    f"TokenKey len={len(tok)}", "Replace TokenKey with a >=64-char random secret."
                ))
    return findings
