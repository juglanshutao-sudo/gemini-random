"""Tandoor Recipes offline security auditor (V2 Hardened — CVE-2026-134834 / GHSA-w2w7-p7v9-3x6r)."""
from __future__ import annotations
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, extract_compose_services, extract_service_env,
    compose_files_in, extract_image_tag, resolve_var, parse_semver, is_weak_secret, is_port_public,
)


def _is_vulnerable_tandoor(image: str) -> bool:
    tag = extract_image_tag(image)
    if tag is None or tag in ("latest", "2", "2.7"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return True
    maj, min_, pat, _ = sv
    return (maj, min_, pat) < (2, 7, 4)


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_flat = {k: v for k, (v, _) in parse_env_file(target / ".env").items()}

    def _check_env(emap: dict, fname: str, default_line: int):
        if emap.get("DEBUG", "").lower() in ("1", "true", "yes"):
            findings.append(Finding(
                "TANDOOR-002", "high", "Tandoor DEBUG mode enabled",
                fname, default_line, f"DEBUG={emap.get('DEBUG')}",
                "Set DEBUG=0 in production.",
            ))
        if "SECRET_KEY_FILE" not in emap and is_weak_secret(emap.get("SECRET_KEY", ""), min_len=32):
            findings.append(Finding(
                "TANDOOR-003", "critical", "Weak or missing Django SECRET_KEY",
                fname, default_line, "SECRET_KEY missing or < 32 chars",
                "Generate a 50+ char random SECRET_KEY.",
            ))
        ah = emap.get("ALLOWED_HOSTS", "")
        hosts = [x.strip() for x in ah.split(",") if x.strip()]
        if any(h == "*" or h.startswith("*.") for h in hosts):
            findings.append(Finding(
                "TANDOOR-004", "high", "Wildcard ALLOWED_HOSTS weakens Host header validation",
                fname, default_line, f"ALLOWED_HOSTS={ah}",
                "Restrict ALLOWED_HOSTS to explicit Tandoor domain(s) without wildcards.",
            ))
        if "POSTGRES_PASSWORD_FILE" not in emap and is_weak_secret(emap.get("POSTGRES_PASSWORD", ""), min_len=12):
            findings.append(Finding(
                "TANDOOR-005", "high", "Weak or missing POSTGRES_PASSWORD",
                fname, default_line, "POSTGRES_PASSWORD weak/default",
                "Use a strong random database password (>= 12 chars).",
            ))
        if emap.get("ENABLE_SIGNUP", "").lower() in ("1", "true", "yes"):
            findings.append(Finding(
                "TANDOOR-006", "medium", "Public self-signup ENABLE_SIGNUP=1 expands authenticated attack surface",
                fname, default_line, "ENABLE_SIGNUP=1",
                "Disable ENABLE_SIGNUP=0 on private instances to reduce exposure to CVE-2026-134834.",
                "CVE-2026-134834",
            ))

    matched_service = False
    for cpath in compose_files_in(target):
        cname = cpath.name
        services, lmap = extract_compose_services(cpath)
        for sname, svc in services.items():
            if not isinstance(svc, dict):
                continue
            line = lmap.get(f"{sname}.image", lmap.get(sname, 1))
            img = resolve_var(str(svc.get("image", "")), env_flat)
            s_env = {**env_flat, **extract_service_env(svc, target)}
            if any(k in img.lower() for k in ("recipes", "tandoor", "vabene1111")):
                matched_service = True
                if _is_vulnerable_tandoor(img):
                    findings.append(Finding(
                        "TANDOOR-001", "critical",
                        "Vulnerable Tandoor Recipes image (< 2.7.4, CVE-2026-134834 Nextcloud path traversal)",
                        cname, line, f"image={img}",
                        "Upgrade vabene1111/recipes to >= 2.7.4.",
                        "CVE-2026-134834",
                    ))
                _check_env(s_env, cname, lmap.get(f"{sname}.environment", line))
                for p in (svc.get("ports") or []):
                    if is_port_public(p, s_env):
                        findings.append(Finding(
                            "TANDOOR-007", "medium", "Tandoor web port exposed on 0.0.0.0",
                            cname, lmap.get(f"{sname}.ports", line), f"port={p}",
                            "Bind Tandoor port to 127.0.0.1 behind a TLS reverse proxy.",
                        ))
    if not matched_service and env_flat:
        _check_env(env_flat, ".env", 1)
    return findings
