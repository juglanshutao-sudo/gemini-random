"""Authelia offline security auditor (CVE-2026-33525 / GHSA-gmfg-3v4q-9qr4)."""
from __future__ import annotations
from pathlib import Path
from typing import List
import yaml
from .engine import (
    Finding, parse_env_file, extract_compose_services, extract_service_env,
    resolve_var, parse_semver, is_weak_secret, is_port_public,
)


def _is_vulnerable_authelia_image(image: str) -> bool:
    if ":" not in image:
        return True
    tag = image.rsplit(":", 1)[1].split("@", 1)[0].strip().lower()
    if tag in ("latest", "4", "4.39"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return False
    maj, min_, pat, _ = sv
    return (maj, min_, pat) == (4, 39, 15)


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_raw = parse_env_file(target / ".env")
    env_flat = {k: v for k, (v, _) in env_raw.items()}

    for cname in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
        cpath = target / cname
        if not cpath.is_file():
            continue
        services, lmap = extract_compose_services(cpath)
        for sname, svc in services.items():
            if not isinstance(svc, dict):
                continue
            line = lmap.get(sname, 1)
            img = resolve_var(str(svc.get("image", "")), env_flat)
            if "authelia" in img.lower():
                if _is_vulnerable_authelia_image(img):
                    findings.append(Finding(
                        "AUTHELIA-001", "high",
                        "Vulnerable or unpinned Authelia image (CVE-2026-33525 CSP/XSS)",
                        cname, line, f"image={img}",
                        "Upgrade Authelia to >= 4.39.16 (or avoid 4.39.15) and pin version tag.",
                        "CVE-2026-33525",
                    ))
                for p in (svc.get("ports") or []):
                    if is_port_public(p):
                        findings.append(Finding(
                            "AUTHELIA-002", "medium",
                            "Authelia port exposed directly on 0.0.0.0",
                            cname, line, f"port={p}",
                            "Bind Authelia port 9091 to 127.0.0.1 behind a TLS reverse proxy.",
                        ))

    cfg_path = target / "configuration.yml"
    if cfg_path.is_file():
        try:
            cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8", errors="replace")) or {}
        except Exception:
            cfg = {}
        if isinstance(cfg, dict):
            # CSP template check (directly tied to CVE-2026-33525 exploit condition)
            csp = ((cfg.get("server") or {}).get("headers") or {}).get("csp_template")
            if isinstance(csp, str):
                low_csp = csp.lower()
                if "unsafe-inline" in low_csp or "unsafe-eval" in low_csp or low_csp.strip() == "":
                    findings.append(Finding(
                        "AUTHELIA-003", "high",
                        "Weakened or disabled server.headers.csp_template enables CVE-2026-33525 XSS",
                        "configuration.yml", 1, f"csp_template={csp}",
                        "Remove custom csp_template to restore Authelia safe default nonce-based CSP.",
                        "CVE-2026-33525",
                    ))
            # Secrets
            jwt_sec = str(((cfg.get("identity_validation") or {}).get("reset_password") or {}).get("jwt_secret", cfg.get("jwt_secret", "")))
            if is_weak_secret(jwt_sec, min_len=32):
                findings.append(Finding(
                    "AUTHELIA-004", "critical", "Weak or missing Authelia JWT secret",
                    "configuration.yml", 1, "jwt_secret missing or < 32 chars",
                    "Configure a 64-byte random secret via file/env secret.",
                ))
            sess = cfg.get("session") or {}
            if is_weak_secret(str(sess.get("secret", "")), min_len=32):
                findings.append(Finding(
                    "AUTHELIA-005", "critical", "Weak or missing session.secret",
                    "configuration.yml", 1, "session.secret missing or < 32 chars",
                    "Set session.secret to a 64-byte random value.",
                ))
            for ck in (sess.get("cookies") or []):
                if isinstance(ck, dict) and str(ck.get("same_site", "lax")).lower() == "none":
                    findings.append(Finding(
                        "AUTHELIA-006", "medium", "Session cookie same_site set to none",
                        "configuration.yml", 1, f"domain={ck.get('domain')} same_site=none",
                        "Use same_site: lax or strict on Authelia session cookies.",
                    ))
            enc_key = str((cfg.get("storage") or {}).get("encryption_key", ""))
            if is_weak_secret(enc_key, min_len=32):
                findings.append(Finding(
                    "AUTHELIA-007", "critical", "Weak or missing storage.encryption_key",
                    "configuration.yml", 1, "storage.encryption_key missing or < 32 chars",
                    "Set storage.encryption_key to a 64-byte random value.",
                ))
            ac = cfg.get("access_control") or {}
            if str(ac.get("default_policy", "deny")).lower() == "bypass":
                findings.append(Finding(
                    "AUTHELIA-008", "high", "access_control.default_policy set to bypass",
                    "configuration.yml", 1, "default_policy=bypass",
                    "Set access_control.default_policy to deny.",
                ))
    return findings
