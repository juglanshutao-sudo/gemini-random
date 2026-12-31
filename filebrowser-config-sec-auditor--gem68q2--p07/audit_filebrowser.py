#!/usr/bin/env python3
"""Static security auditor for FileBrowser settings.json / .env configurations."""
import argparse
import json
import posixpath
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

DANGEROUS_ROOTS = {"/", "/etc", "/root", "/var", "/usr", "/home", "c:\\", "c:/"}
DANGEROUS_CMDS = {"sh", "bash", "zsh", "dash", "curl", "wget", "nc", "ncat", "python", "python3", "perl", "ruby", "rm", "chmod", "chown"}
LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def parse_input(text: str) -> dict:
    stripped = text.strip()
    if stripped.startswith("{"):
        data = json.loads(stripped)
        if not isinstance(data, dict):
            raise ValueError("JSON root must be an object")
        return data
    # Fallback: .env FB_* keys
    cfg = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export ") or line.startswith("export\t"):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        val = v.strip()
        if val and val[0] in ("'", '"'):
            q = val[0]
            end = val.find(q, 1)
            if end != -1:
                val = val[1:end]
            else:
                val = val[1:]
        else:
            val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        cfg[k.strip().upper()] = val
    return cfg


def is_truthy(val) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


def audit_config(cfg: dict) -> list:
    findings = []
    auth = cfg.get("auth") if isinstance(cfg.get("auth"), dict) else {}
    auth_method = str(auth.get("method", cfg.get("auth.method", cfg.get("FB_AUTH_METHOD", "json")))).strip().lower()
    noauth = is_truthy(cfg.get("FB_NOAUTH", False)) or auth_method == "noauth"
    if noauth:
        findings.append({
            "id": "FB-01",
            "severity": "CRITICAL",
            "key": "auth.method/FB_NOAUTH",
            "message": "Authentication is disabled (noauth/FB_NOAUTH=true), exposing file read/write/delete to any client.",
            "remediation": "Use auth.method='json' or authenticated 'proxy' behind an identity-aware reverse proxy."
        })

    root_dir = str(cfg.get("root", cfg.get("FB_ROOT", ""))).strip()
    norm_root = posixpath.normpath(root_dir.replace("\\", "/")).lower() if root_dir else ""
    if norm_root in DANGEROUS_ROOTS or root_dir.lower() in DANGEROUS_ROOTS:
        findings.append({
            "id": "FB-02",
            "severity": "CRITICAL",
            "key": "root",
            "message": f"FileBrowser root='{root_dir}' exposes sensitive host system directories.",
            "remediation": "Restrict root to a dedicated data mount (e.g., /srv/files)."
        })

    # Shell commands allowlist check
    cmds_raw = cfg.get("commands", cfg.get("defaults", {}).get("commands") if isinstance(cfg.get("defaults"), dict) else None)
    cmd_list = []
    if isinstance(cmds_raw, list):
        cmd_list = [str(x) for x in cmds_raw]
    elif isinstance(cmds_raw, dict):
        for v in cmds_raw.values():
            if isinstance(v, list):
                cmd_list.extend(str(x) for x in v)
    elif isinstance(cmds_raw, str):
        cmd_list = [cmds_raw]

    risky_cmds = []
    for c in cmd_list:
        for raw_tok in re.split(r"[\s;|&]+", c.strip()):
            tok = raw_tok.replace("\\", "/").split("/")[-1].lower()
            if tok in DANGEROUS_CMDS:
                risky_cmds.append(tok)
    if risky_cmds:
        findings.append({
            "id": "FB-03",
            "severity": "CRITICAL",
            "key": "commands",
            "message": f"Arbitrary/high-risk shell commands allowed: {sorted(set(risky_cmds))}.",
            "remediation": "Remove shell interpreters and destructive utilities from allowed commands."
        })

    address = str(cfg.get("address", cfg.get("FB_ADDRESS", ""))).strip().lower()
    cert = str(cfg.get("cert", cfg.get("FB_CERT", ""))).strip()
    key = str(cfg.get("key", cfg.get("FB_KEY", ""))).strip()
    if address in ("", "0.0.0.0", "::") and (not cert or not key):
        findings.append({
            "id": "FB-04",
            "severity": "HIGH",
            "key": "address/cert/key",
            "message": f"Listening on '{address or 'all interfaces'}' without TLS cert and key.",
            "remediation": "Bind to 127.0.0.1 behind a TLS reverse proxy or set both cert and key."
        })

    if is_truthy(cfg.get("signup", cfg.get("FB_SIGNUP", False))):
        findings.append({
            "id": "FB-05",
            "severity": "HIGH",
            "key": "signup",
            "message": "Public self-registration (signup=true) is enabled.",
            "remediation": "Set signup=false and provision accounts explicitly."
        })

    if auth_method == "proxy":
        header = str(auth.get("header", cfg.get("auth.header", cfg.get("FB_AUTH_HEADER", "")))).strip()
        if not header:
            findings.append({
                "id": "FB-06",
                "severity": "HIGH",
                "key": "auth.header",
                "message": "auth.method='proxy' is configured without specifying auth.header.",
                "remediation": "Specify the exact reverse-proxy identity header (e.g., X-Forwarded-User) and lock down direct access."
            })

    min_pw = cfg.get("minimumPasswordLength", cfg.get("FB_MINIMUM_PASSWORD_LENGTH"))
    if min_pw is not None:
        try:
            if int(min_pw) < 12:
                findings.append({
                    "id": "FB-07",
                    "severity": "MEDIUM",
                    "key": "minimumPasswordLength",
                    "message": f"minimumPasswordLength={min_pw} is below 12 characters.",
                    "remediation": "Set minimumPasswordLength to at least 12."
                })
        except (TypeError, ValueError):
            findings.append({
                "id": "FB-07",
                "severity": "MEDIUM",
                "key": "minimumPasswordLength",
                "message": f"minimumPasswordLength='{min_pw}' is invalid.",
                "remediation": "Set minimumPasswordLength to an integer >= 12."
            })

    base_url = str(cfg.get("baseURL", cfg.get("FB_BASEURL", ""))).strip()
    try:
        parsed_bu = urlparse(base_url)
    except ValueError:
        parsed_bu = None
    if parsed_bu and parsed_bu.scheme.lower() == "http":
        host = (parsed_bu.hostname or "").lower()
        if host not in LOOPBACK:
            findings.append({
                "id": "FB-08",
                "severity": "MEDIUM",
                "key": "baseURL",
                "message": f"baseURL uses cleartext http:// on non-loopback host '{host}'.",
                "remediation": "Use relative path (e.g., '/files') or https://."
            })

    return findings


def self_test() -> None:
    vuln = json.dumps({
        "address": "0.0.0.0",
        "root": "/",
        "signup": True,
        "minimumPasswordLength": 6,
        "auth": {"method": "noauth"},
        "commands": ["bash -c id", "rm -rf /tmp/x"],
        "baseURL": "http://files.example.com/fb"
    })
    vf = audit_config(parse_input(vuln))
    v_ids = {f["id"] for f in vf}
    assert v_ids == {"FB-01", "FB-02", "FB-03", "FB-04", "FB-05", "FB-07", "FB-08"}, f"Unexpected {v_ids}"

    hard = json.dumps({
        "address": "127.0.0.1",
        "root": "/srv/files",
        "signup": False,
        "minimumPasswordLength": 14,
        "auth": {"method": "json"},
        "commands": ["ls", "sha256sum"],
        "baseURL": "/files"
    })
    hf = audit_config(parse_input(hard))
    assert hf == [], f"Expected 0 findings on hardened config, got {hf}"
    env_edge = 'FB_AUTH_METHOD="proxy" # missing header\nFB_ROOT="/var/../etc"\nFB_BASEURL=HTTP://files.example.com\n'
    ef = audit_config(parse_input(env_edge))
    assert {"FB-02", "FB-06", "FB-08"}.issubset({f["id"] for f in ef}), f"Edge cases missed: {ef}"
    print(f"FILEBROWSER AUDITOR SELF-TEST PASS: vuln_findings={len(vf)}, hardened_findings=0")


def main():
    ap = argparse.ArgumentParser(description="Audit FileBrowser JSON or .env security configuration.")
    ap.add_argument("--config", help="Path to settings.json or .env")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in fixture tests")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide --config <file> or --self-test")
    findings = audit_config(parse_input(Path(args.config).read_text(encoding="utf-8")))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']} ({f['key']}): {f['message']}")
        if not findings:
            print("PASS: 0 security issues found.")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)


if __name__ == "__main__":
    main()
