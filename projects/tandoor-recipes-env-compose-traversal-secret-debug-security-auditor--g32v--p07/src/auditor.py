"""Tandoor Recipes offline security auditor (CVE-2026-134834 / GHSA-w2w7-p7v9-3x6r)."""
from __future__ import annotations
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, extract_compose_services, extract_service_env,
    resolve_var, parse_semver, is_weak_secret, is_port_public,
)


def _is_vulnerable_tandoor(image: str) -> bool:
    if ":" not in image:
        return True
    tag = image.rsplit(":", 1)[1].split("@", 1)[0].strip().lower()
    if tag in ("latest", "2", "2.7"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return False
    maj, min_, pat, _ = sv
    return (maj, min_, pat) < (2, 7, 4)


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_raw = parse_env_file(target / ".env")
    env_flat = {k: v for k, (v, _) in env_raw.items()}

    def _check_env(emap: dict, fname: str, default_line: int):
        if emap.get("DEBUG", "").lower() in ("1", "true", "yes"):
            findings.append(Finding(
                "TANDOOR-002", "high", "Tandoor DEBUG mode enabled",
                fname, default_line, f"DEBUG={emap.get('DEBUG')}",
                "Set DEBUG=0 in production.",
            ))
        if is_weak_secret(emap.get("SECRET_KEY", ""), min_len=32):
            findings.append(Finding(
                "TANDOOR-003", "critical", "Weak or missing Django SECRET_KEY",
                fname, default_line, "SECRET_KEY missing or < 32 chars",
                "Generate a 50+ char random SECRET_KEY.",
            ))
        ah = emap.get("ALLOWED_HOSTS", "")
        if "*" in [x.strip() for x in ah.split(",")]:
            findings.append(Finding(
                "TANDOOR-004", "high", "Wildcard ALLOWED_HOSTS=* disables Host header validation",
                fname, default_line, f"ALLOWED_HOSTS={ah}",
                "Restrict ALLOWED_HOSTS to your explicit Tandoor domain(s).",
            ))
        if is_weak_secret(emap.get("POSTGRES_PASSWORD", ""), min_len=12):
            findings.append(Finding(
                "TANDOOR-005", "high", "Weak or missing POSTGRES_PASSWORD",
                fname, default_line, "POSTGRES_PASSWORD weak/default",
                "Use a strong random database password (>= 12 chars).",
            ))
        if emap.get("ENABLE_SIGNUP", "").lower() in ("1", "true", "yes"):
            findings.append(Finding(
                "TANDOOR-006", "medium", "Public self-signup ENABLE_SIGNUP=1 expands authenticated attack surface",
                fname, default_line, "ENABLE_SIGNUP=1",
                "Disable ENABLE_SIGNUP=0 on private instances to reduce exposure to authenticated bugs like CVE-2026-134834.",
                "CVE-2026-134834",
            ))

    seen_compose = False
    for cname in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
        cpath = target / cname
        if not cpath.is_file():
            continue
        seen_compose = True
        services, lmap = extract_compose_services(cpath)
        for sname, svc in services.items():
            if not isinstance(svc, dict):
                continue
            line = lmap.get(sname, 1)
            img = resolve_var(str(svc.get("image", "")), env_flat)
            s_env = {**env_flat, **extract_service_env(svc, target)}
            if "recipes" in img.lower() or "tandoor" in img.lower() or "vabene1111" in img.lower():
                if _is_vulnerable_tandoor(img):
                    findings.append(Finding(
                        "TANDOOR-001", "critical",
                        "Vulnerable Tandoor Recipes image (< 2.7.4, CVE-2026-134834 Nextcloud path traversal)",
                        cname, line, f"image={img}",
                        "Upgrade vabene1111/recipes to >= 2.7.4.",
                        "CVE-2026-134834",
                    ))
                _check_env(s_env, cname, line)
                for p in (svc.get("ports") or []):
                    if is_port_public(p):
                        findings.append(Finding(
                            "TANDOOR-007", "medium", "Tandoor web port exposed on 0.0.0.0",
                            cname, line, f"port={p}",
                            "Bind Tandoor port to 127.0.0.1 behind a TLS reverse proxy.",
                        ))
    if not seen_compose and env_flat:
        _check_env(env_flat, ".env", 1)
    return findings
