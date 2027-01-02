"""Authelia offline security auditor (V2 Hardened — CVE-2026-33525 / GHSA-gmfg-3v4q-9qr4)."""
from __future__ import annotations
from pathlib import Path
from typing import List
from .engine import (
    Finding, parse_env_file, extract_compose_services, extract_service_env,
    compose_files_in, extract_image_tag, load_yaml_with_lines,
    resolve_var, parse_semver, is_weak_secret, is_port_public,
)


def _is_vulnerable_authelia_image(image: str) -> bool:
    tag = extract_image_tag(image)
    if tag is None or tag in ("latest", "4", "4.39"):
        return True
    sv = parse_semver(tag)
    if not sv:
        return True
    maj, min_, pat, _ = sv
    return (maj, min_, pat) == (4, 39, 15)


def audit_directory(target: Path) -> List[Finding]:
    findings: List[Finding] = []
    env_flat = {k: v for k, (v, _) in parse_env_file(target / ".env").items()}
    merged_svc_env = dict(env_flat)

    for cpath in compose_files_in(target):
        cname = cpath.name
        services, lmap = extract_compose_services(cpath)
        for sname, svc in services.items():
            if not isinstance(svc, dict):
                continue
            line = lmap.get(f"{sname}.image", lmap.get(sname, 1))
            img = resolve_var(str(svc.get("image", "")), env_flat)
            if "authelia" in img.lower():
                s_env = {**env_flat, **extract_service_env(svc, target)}
                merged_svc_env.update(s_env)
                if _is_vulnerable_authelia_image(img):
                    findings.append(Finding(
                        "AUTHELIA-001", "high",
                        "Vulnerable or unpinned Authelia image (CVE-2026-33525 CSP/XSS in 4.39.15)",
                        cname, line, f"image={img}",
                        "Upgrade Authelia to >= 4.39.16 and pin an explicit version tag.",
                        "CVE-2026-33525",
                    ))
                for p in (svc.get("ports") or []):
                    if is_port_public(p, s_env):
                        findings.append(Finding(
                            "AUTHELIA-002", "medium",
                            "Authelia port exposed directly on 0.0.0.0",
                            cname, lmap.get(f"{sname}.ports", line), f"port={p}",
                            "Bind Authelia port 9091 to 127.0.0.1 behind a TLS reverse proxy.",
                        ))

    for cfg_name in ("configuration.yml", "configuration.yaml"):
        cfg_path = target / cfg_name
        if not cfg_path.is_file():
            continue
        cfg, cmap = load_yaml_with_lines(cfg_path)
        csp = ((cfg.get("server") or {}).get("headers") or {}).get("csp_template")
        if isinstance(csp, str):
            low_csp = csp.lower()
            if "unsafe-inline" in low_csp or "unsafe-eval" in low_csp or low_csp.strip() == "":
                findings.append(Finding(
                    "AUTHELIA-003", "high",
                    "Weakened or disabled server.headers.csp_template enables CVE-2026-33525 XSS",
                    cfg_name, cmap.get("server.headers.csp_template", 1), f"csp_template={csp}",
                    "Remove custom csp_template to restore Authelia safe default nonce-based CSP.",
                    "CVE-2026-33525",
                ))

        # Check JWT secret (honoring *_FILE or non-weak compose env override)
        jwt_file_set = any(k in merged_svc_env for k in (
            "AUTHELIA_IDENTITY_VALIDATION_RESET_PASSWORD_JWT_SECRET_FILE", "AUTHELIA_JWT_SECRET_FILE",
        ))
        jwt_sec = merged_svc_env.get(
            "AUTHELIA_IDENTITY_VALIDATION_RESET_PASSWORD_JWT_SECRET",
            merged_svc_env.get(
                "AUTHELIA_JWT_SECRET",
                str(((cfg.get("identity_validation") or {}).get("reset_password") or {}).get("jwt_secret", cfg.get("jwt_secret", ""))),
            ),
        )
        if not jwt_file_set and is_weak_secret(jwt_sec, min_len=32):
            findings.append(Finding(
                "AUTHELIA-004", "critical", "Weak or missing Authelia JWT secret",
                cfg_name, cmap.get("identity_validation.reset_password.jwt_secret", cmap.get("jwt_secret", 1)),
                "jwt_secret missing or < 32 chars",
                "Configure a 64-byte random secret via file/env secret.",
            ))

        sess = cfg.get("session") or {}
        sess_file_set = "AUTHELIA_SESSION_SECRET_FILE" in merged_svc_env
        sess_sec = merged_svc_env.get("AUTHELIA_SESSION_SECRET", str(sess.get("secret", "")))
        if not sess_file_set and is_weak_secret(sess_sec, min_len=32):
            findings.append(Finding(
                "AUTHELIA-005", "critical", "Weak or missing session.secret",
                cfg_name, cmap.get("session.secret", 1), "session.secret missing or < 32 chars",
                "Set session.secret to a 64-byte random value.",
            ))
        for ck in (sess.get("cookies") or []):
            if isinstance(ck, dict) and str(ck.get("same_site", "lax")).lower() == "none":
                findings.append(Finding(
                    "AUTHELIA-006", "medium", "Session cookie same_site set to none",
                    cfg_name, cmap.get("session.cookies", 1), f"domain={ck.get('domain')} same_site=none",
                    "Use same_site: lax or strict on Authelia session cookies.",
                ))

        enc_file_set = "AUTHELIA_STORAGE_ENCRYPTION_KEY_FILE" in merged_svc_env
        enc_key = merged_svc_env.get("AUTHELIA_STORAGE_ENCRYPTION_KEY", str((cfg.get("storage") or {}).get("encryption_key", "")))
        if not enc_file_set and is_weak_secret(enc_key, min_len=32):
            findings.append(Finding(
                "AUTHELIA-007", "critical", "Weak or missing storage.encryption_key",
                cfg_name, cmap.get("storage.encryption_key", 1), "storage.encryption_key missing or < 32 chars",
                "Set storage.encryption_key to a 64-byte random value.",
            ))

        ac = cfg.get("access_control") or {}
        if str(ac.get("default_policy", "deny")).lower() == "bypass":
            findings.append(Finding(
                "AUTHELIA-008", "high", "access_control.default_policy set to bypass",
                cfg_name, cmap.get("access_control.default_policy", 1), "default_policy=bypass",
                "Set access_control.default_policy to deny.",
            ))
    return findings
