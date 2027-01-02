#!/usr/bin/env python3
"""
MicroBin (.env) Self-Hosted Pastebin Security Configuration Auditor.

Audits MicroBin environment configuration files against self-hosted deployment security practices:
- Public paste listing exposure (`MICROBIN_NO_LISTING`)
- Weak/missing uploader and admin credentials (`MICROBIN_UPLOADER_PASSWORD`, `MICROBIN_AUTH_ADMIN_*`)
- Plaintext HTTP `MICROBIN_PUBLIC_PATH`
- Unbounded or oversized file uploads (`MICROBIN_NO_FILE_UPLOAD`, `MICROBIN_MAX_FILE_SIZE_*`)
- Unencrypted storage / editable pastes / missing burn-after-read or private defaults
- Wildcard bind address (`MICROBIN_BIND=0.0.0.0`) without reverse proxy notice
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse


SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "microbin",
    "123456", "test", "default", "paste", "root", "pass",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    line: int
    message: str
    remediation: str


def _strip_comment(val: str) -> str:
    in_s = False
    in_d = False
    esc = False
    out: List[str] = []
    for ch in val:
        if esc:
            out.append(ch)
            esc = False
            continue
        if ch == "\\" and in_d:
            out.append(ch)
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
            out.append(ch)
            continue
        if ch == '"' and not in_s:
            in_d = not in_d
            out.append(ch)
            continue
        if ch == "#" and not in_s and not in_d:
            break
        out.append(ch)
    return "".join(out).strip()


def _unquote(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
        return val[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if len(val) >= 2 and val[0] == "'" and val[-1] == "'":
        return val[1:-1]
    return val


def parse_env(text: str) -> Dict[str, Tuple[str, int]]:
    env: Dict[str, Tuple[str, int]] = {}
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^export\s+", line):
            line = re.sub(r"^export\s+", "", line, count=1).strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip().upper()
        val = _unquote(_strip_comment(v))
        if key:
            env[key] = (val, lineno)
    return env


def _is_true(val: Optional[str]) -> bool:
    return (val or "").strip().lower() in {"true", "1", "yes", "on"}


def _is_false(val: Optional[str]) -> bool:
    return (val or "").strip().lower() in {"false", "0", "no", "off"}


def audit_microbin_env(text: str) -> dict:
    env = parse_env(text)
    findings: List[Finding] = []

    def get(key: str) -> Tuple[Optional[str], int]:
        return env.get(key, (None, 0))

    # 1. Public paste listing exposure
    no_listing, ln_nl = get("MICROBIN_NO_LISTING")
    if not _is_true(no_listing):
        findings.append(Finding(
            "MBIN-001", "CRITICAL", "MICROBIN_NO_LISTING", ln_nl,
            "`MICROBIN_NO_LISTING` is not `true`; all non-private pastes are publicly enumerated on `/list`.",
            "Set `MICROBIN_NO_LISTING=true` to disable public paste directory enumeration."
        ))

    # 2. Admin credentials check
    adm_user, ln_au = get("MICROBIN_AUTH_ADMIN_USERNAME")
    adm_pass, ln_ap = get("MICROBIN_AUTH_ADMIN_PASSWORD")
    if adm_user or adm_pass:
        if (adm_user or "").strip().lower() in {"admin", "root", "microbin", ""}:
            findings.append(Finding(
                "MBIN-002", "MEDIUM", "MICROBIN_AUTH_ADMIN_USERNAME", ln_au,
                f"Predictable admin username (`{adm_user}`) configured.",
                "Use a non-default admin username."
            ))
        if not adm_pass or adm_pass.strip().lower() in WEAK_SECRETS or len(adm_pass.strip()) < 14:
            findings.append(Finding(
                "MBIN-003", "CRITICAL", "MICROBIN_AUTH_ADMIN_PASSWORD", ln_ap or ln_au,
                "Admin password is missing, default, or shorter than 14 characters.",
                "Set a strong >= 16-char `MICROBIN_AUTH_ADMIN_PASSWORD`."
            ))

    # 3. Uploader authentication
    up_pass, ln_up = get("MICROBIN_UPLOADER_PASSWORD")
    read_only, _ = get("MICROBIN_READONLY")
    if not _is_true(read_only):
        if up_pass is None or up_pass.strip() == "":
            findings.append(Finding(
                "MBIN-004", "HIGH", "MICROBIN_UPLOADER_PASSWORD", ln_up,
                "Instance allows unauthenticated paste creation (`MICROBIN_UPLOADER_PASSWORD` unset and not read-only).",
                "Set a strong `MICROBIN_UPLOADER_PASSWORD` or put MicroBin behind SSO/VPN authentication."
            ))
        elif up_pass.strip().lower() in WEAK_SECRETS or len(up_pass.strip()) < 12:
            findings.append(Finding(
                "MBIN-005", "HIGH", "MICROBIN_UPLOADER_PASSWORD", ln_up,
                "`MICROBIN_UPLOADER_PASSWORD` is weak or shorter than 12 characters.",
                "Use a high-entropy passphrase (>= 16 chars)."
            ))

    # 4. Plaintext HTTP public path
    pub_path, ln_pp = get("MICROBIN_PUBLIC_PATH")
    if pub_path:
        parsed = urlparse(pub_path)
        if parsed.scheme.lower() == "http" and (parsed.hostname or "").lower() not in {"localhost", "127.0.0.1", "::1"}:
            findings.append(Finding(
                "MBIN-006", "HIGH", "MICROBIN_PUBLIC_PATH", ln_pp,
                f"`MICROBIN_PUBLIC_PATH` uses plaintext HTTP (`{pub_path}`), exposing paste URLs and tokens in transit.",
                "Serve MicroBin over HTTPS and set `MICROBIN_PUBLIC_PATH=https://...`."
            ))
        elif parsed.scheme.lower() not in {"http", "https"}:
            findings.append(Finding(
                "MBIN-007", "MEDIUM", "MICROBIN_PUBLIC_PATH", ln_pp,
                f"Malformed URL scheme in `MICROBIN_PUBLIC_PATH`: `{pub_path}`.",
                "Use a valid `https://host/` URL."
            ))

    # 5. File upload size limits
    no_upload, _ = get("MICROBIN_NO_FILE_UPLOAD")
    if not _is_true(no_upload):
        for sz_key in ("MICROBIN_MAX_FILE_SIZE_UNENCRYPTED_MB", "MICROBIN_MAX_FILE_SIZE_ENCRYPTED_MB"):
            sz_val, ln_sz = get(sz_key)
            if sz_val is not None:
                try:
                    mb = float(sz_val)
                    if not math.isfinite(mb):
                        raise ValueError("non-finite")
                    if mb <= 0 or mb > 256:
                        findings.append(Finding(
                            "MBIN-008", "MEDIUM", sz_key, ln_sz,
                            f"`{sz_key}={sz_val}` is unbounded or > 256 MB, risking disk exhaustion.",
                            f"Set `{sz_key}` to a conservative limit (e.g., 16 or 64 MB) or set `MICROBIN_NO_FILE_UPLOAD=true`."
                        ))
                except ValueError:
                    findings.append(Finding(
                        "MBIN-009", "LOW", sz_key, ln_sz,
                        f"Non-numeric value `{sz_val}` for `{sz_key}`.",
                        "Provide a positive integer value in MB."
                    ))

    # 6. Default private & encryption settings
    priv, ln_pr = get("MICROBIN_PRIVATE")
    if priv is not None and _is_false(priv):
        findings.append(Finding(
            "MBIN-010", "MEDIUM", "MICROBIN_PRIVATE", ln_pr,
            "`MICROBIN_PRIVATE=false` makes new pastes non-private by default.",
            "Set `MICROBIN_PRIVATE=true` so pastes default to unlisted/private."
        ))

    enc_client, ln_ec = get("MICROBIN_ENCRYPTION_CLIENT_SIDE")
    enc_server, ln_es = get("MICROBIN_ENCRYPTION_SERVER_SIDE")
    if enc_client is not None and _is_false(enc_client) and (enc_server is None or _is_false(enc_server)):
        findings.append(Finding(
            "MBIN-011", "HIGH", "MICROBIN_ENCRYPTION_CLIENT_SIDE", ln_ec,
            "Both client-side and server-side paste encryption are disabled.",
            "Enable `MICROBIN_ENCRYPTION_CLIENT_SIDE=true` and/or `MICROBIN_ENCRYPTION_SERVER_SIDE=true`."
        ))

    # 7. Wildcard bind without loopback isolation
    bind, ln_b = get("MICROBIN_BIND")
    if bind and bind.strip() in {"0.0.0.0", "::"}:
        findings.append(Finding(
            "MBIN-012", "LOW", "MICROBIN_BIND", ln_b,
            f"`MICROBIN_BIND={bind}` exposes MicroBin directly on all network interfaces without native TLS.",
            "Bind `MICROBIN_BIND=127.0.0.1` and terminate TLS at a reverse proxy (Caddy/Nginx)."
        ))

    penalty = sum(SEVERITY_PENALTY.get(f.severity, 0) for f in findings)
    score = max(0, 100 - penalty)
    counts = {sev: sum(1 for f in findings if f.severity == sev) for sev in SEVERITY_PENALTY}
    return {
        "tool": "microbin-env-pastebin-sec-auditor",
        "score": score,
        "grade": "A" if score >= 90 else ("B" if score >= 75 else ("C" if score >= 55 else "F")),
        "counts": counts,
        "vars_parsed": len(env),
        "findings": [asdict(f) for f in findings],
    }


def _self_test() -> None:
    insecure_env = """
    # Vulnerable MicroBin .env
    export MICROBIN_NO_LISTING=false
    MICROBIN_AUTH_ADMIN_USERNAME=admin
    MICROBIN_AUTH_ADMIN_PASSWORD="password" # weak
    MICROBIN_UPLOADER_PASSWORD=short
    MICROBIN_PUBLIC_PATH=http://paste.example.org/
    MICROBIN_NO_FILE_UPLOAD=false
    MICROBIN_MAX_FILE_SIZE_UNENCRYPTED_MB=1024
    MICROBIN_PRIVATE=false
    MICROBIN_ENCRYPTION_CLIENT_SIDE=false
    MICROBIN_ENCRYPTION_SERVER_SIDE=false
    MICROBIN_BIND=0.0.0.0
    """
    res_bad = audit_microbin_env(insecure_env)
    ids_bad = {f["rule_id"] for f in res_bad["findings"]}
    expected = {"MBIN-001", "MBIN-002", "MBIN-003", "MBIN-005", "MBIN-006", "MBIN-008", "MBIN-010", "MBIN-011", "MBIN-012"}
    assert expected.issubset(ids_bad), f"Missing rules: {expected - ids_bad}"

    hardened_env = """
    export MICROBIN_NO_LISTING=true
    MICROBIN_AUTH_ADMIN_USERNAME=ops_paste_mgr
    MICROBIN_AUTH_ADMIN_PASSWORD="S#tr0ngAdm1nPass!2027"
    MICROBIN_UPLOADER_PASSWORD="Upl0@d3r#Secr3t_2027"
    MICROBIN_PUBLIC_PATH=https://paste.acme-sec.org/
    MICROBIN_NO_FILE_UPLOAD=false
    MICROBIN_MAX_FILE_SIZE_UNENCRYPTED_MB=32
    MICROBIN_MAX_FILE_SIZE_ENCRYPTED_MB=32
    MICROBIN_PRIVATE=true
    MICROBIN_ENCRYPTION_CLIENT_SIDE=true
    MICROBIN_ENCRYPTION_SERVER_SIDE=true
    MICROBIN_BIND=127.0.0.1
    """
    res_good = audit_microbin_env(hardened_env)
    assert res_good["score"] == 100, f"Expected 100, got {res_good['score']}: {res_good['findings']}"

    print(
        f"SELF_TEST_PASS: insecure_findings={len(res_bad['findings'])} score={res_bad['score']} | "
        f"hardened_score={res_good['score']}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit MicroBin .env security configuration.")
    parser.add_argument("file", nargs="?", help="Path to microbin.env")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = parser.parse_args()

    if args.self_test:
        _self_test()
        return 0
    if not args.file:
        parser.error("Provide a microbin.env path or use --self-test")

    report = audit_microbin_env(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"MicroBin Security Audit — Score: {report['score']}/100 (Grade {report['grade']})")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}, {f['key']}): {f['message']}")
            print(f"   Fix: {f['remediation']}")
    return 0 if report["counts"]["CRITICAL"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
