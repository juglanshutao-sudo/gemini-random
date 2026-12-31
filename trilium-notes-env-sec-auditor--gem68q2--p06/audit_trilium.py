#!/usr/bin/env python3
"""Static security auditor for Trilium Notes (.env and config.ini) deployments."""
import argparse
import json
import re
import sys
from pathlib import Path

WEAK_SECRETS = {"", "password", "trilium", "changeme", "admin", "secret", "123456"}


def parse_trilium_text(text: str) -> dict:
    cfg = {}
    section = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            continue
        if line.startswith("export ") or line.startswith("export\t"):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip()
        val = v.strip()
        if val and val[0] in ("'", '"'):
            q = val[0]
            end = val.find(q, 1)
            val = val[1:end] if end != -1 else val[1:]
        else:
            val = re.split(r"\s+[#;]", val, maxsplit=1)[0].strip()
        norm_key = f"{section}.{key.lower()}" if section else key.upper()
        cfg[norm_key] = val
    return cfg


def is_truthy(val: str) -> bool:
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


def get_any(cfg: dict, *keys: str, default: str = "") -> str:
    for k in keys:
        if k in cfg:
            return cfg[k]
    return default


def audit_config(cfg: dict) -> list:
    findings = []

    no_auth = get_any(cfg, "TRILIUM_NO_AUTHENTICATION", "TRILIUM_GENERAL_NOAUTHENTICATION", "general.noauthentication", default="false")
    if is_truthy(no_auth):
        findings.append({
            "id": "TR-01",
            "severity": "CRITICAL",
            "key": "noAuthentication",
            "message": "Authentication is completely disabled, granting full read/write/script execution to anyone reaching the server.",
            "remediation": "Set noAuthentication=false and enforce strong password authentication."
        })

    host = get_any(cfg, "TRILIUM_NETWORK_HOST", "network.host", default="127.0.0.1").strip().lower()
    https = get_any(cfg, "TRILIUM_NETWORK_HTTPS", "network.https", default="false")
    if host in ("0.0.0.0", "::", "") and not is_truthy(https):
        findings.append({
            "id": "TR-02",
            "severity": "CRITICAL",
            "key": "network.host/https",
            "message": f"Trilium binds to '{host or 'all interfaces'}' with HTTPS disabled (cleartext note & ETAPI traffic).",
            "remediation": "Bind to 127.0.0.1 behind a TLS reverse proxy or enable network.https=true with valid TLS certs."
        })

    if is_truthy(https):
        cert = get_any(cfg, "TRILIUM_NETWORK_CERTPATH", "network.certpath").strip()
        keyp = get_any(cfg, "TRILIUM_NETWORK_KEYPATH", "network.keypath").strip()
        if not cert or not keyp:
            findings.append({
                "id": "TR-03",
                "severity": "HIGH",
                "key": "network.certPath/keyPath",
                "message": "HTTPS is enabled but certPath or keyPath is missing.",
                "remediation": "Configure valid TLS certificate and private key paths."
            })

    proxy = get_any(cfg, "TRILIUM_NETWORK_TRUSTEDREVERSEPROXY", "network.trustedreverseproxy").strip().lower()
    if proxy in ("*", "0.0.0.0/0", "::/0", "true", "all"):
        findings.append({
            "id": "TR-04",
            "severity": "HIGH",
            "key": "network.trustedReverseProxy",
            "message": f"trustedReverseProxy='{proxy}' trusts arbitrary X-Forwarded-For headers (IP spoofing / rate-limit bypass).",
            "remediation": "Restrict trustedReverseProxy to the exact loopback or reverse-proxy CIDR."
        })

    no_backup = get_any(cfg, "TRILIUM_GENERAL_NOBACKUP", "general.nobackup", "TRILIUM_START_NO_BACKUP", default="false")
    if is_truthy(no_backup):
        findings.append({
            "id": "TR-05",
            "severity": "HIGH",
            "key": "general.noBackup",
            "message": "Automatic SQLite database backups are disabled.",
            "remediation": "Set noBackup=false so daily/weekly/monthly snapshots remain active."
        })

    for secret_key in ("TRILIUM_ETAPI_TOKEN", "TRILIUM_SYNC_PASSWORD"):
        if secret_key in cfg:
            sec_val = cfg[secret_key].strip()
            if sec_val.lower() in WEAK_SECRETS or len(sec_val) < 16:
                findings.append({
                    "id": "TR-06",
                    "severity": "HIGH",
                    "key": secret_key,
                    "message": f"{secret_key} is default or shorter than 16 characters.",
                    "remediation": "Use a high-entropy >= 24-character token or password."
                })

    timeout_raw = get_any(cfg, "TRILIUM_GENERAL_SESSIONTIMEOUT", "general.sessiontimeout").strip()
    if timeout_raw:
        try:
            t_sec = int(timeout_raw)
            if t_sec <= 0 or t_sec > 86400 * 30:
                findings.append({
                    "id": "TR-07",
                    "severity": "MEDIUM",
                    "key": "general.sessionTimeout",
                    "message": f"sessionTimeout={t_sec}s is disabled or exceeds 30 days.",
                    "remediation": "Set sessionTimeout between 3600 (1h) and 2592000 (30d)."
                })
        except ValueError:
            findings.append({
                "id": "TR-07",
                "severity": "MEDIUM",
                "key": "general.sessionTimeout",
                "message": f"sessionTimeout='{timeout_raw}' is not an integer.",
                "remediation": "Provide an integer number of seconds for sessionTimeout."
            })

    return findings


def self_test() -> None:
    vuln_ini = """
    [General]
    noAuthentication=true
    noBackup=true
    sessionTimeout=0
    [Network]
    host=0.0.0.0
    https=false
    trustedReverseProxy=0.0.0.0/0
    """
    vf = audit_config(parse_trilium_text(vuln_ini))
    v_ids = {f["id"] for f in vf}
    assert v_ids == {"TR-01", "TR-02", "TR-04", "TR-05", "TR-07"}, f"Unexpected {v_ids}"

    hard_env = """
    TRILIUM_NO_AUTHENTICATION=false
    TRILIUM_NETWORK_HOST=127.0.0.1
    TRILIUM_NETWORK_HTTPS=true
    TRILIUM_NETWORK_CERTPATH=/etc/ssl/trilium.crt
    TRILIUM_NETWORK_KEYPATH=/etc/ssl/trilium.key
    TRILIUM_NETWORK_TRUSTEDREVERSEPROXY=127.0.0.1
    TRILIUM_GENERAL_NOBACKUP=false
    TRILIUM_ETAPI_TOKEN=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d
    TRILIUM_GENERAL_SESSIONTIMEOUT=86400
    """
    hf = audit_config(parse_trilium_text(hard_env))
    assert hf == [], f"Expected 0 findings on hardened config, got {hf}"
    edge_env = 'TRILIUM_NETWORK_HTTPS="true" # inline\nTRILIUM_ETAPI_TOKEN=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d\nTRILIUM_SYNC_PASSWORD=weak\n'
    ef = audit_config(parse_trilium_text(edge_env))
    assert {"TR-03", "TR-06"}.issubset({f["id"] for f in ef}), f"Expected TR-03 and TR-06, got {ef}"
    print(f"TRILIUM AUDITOR SELF-TEST PASS: vuln_findings={len(vf)}, hardened_findings=0")


def main():
    ap = argparse.ArgumentParser(description="Audit Trilium Notes .env or config.ini security settings.")
    ap.add_argument("--config", help="Path to config.ini or .env")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in fixture tests")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config:
        ap.error("Provide --config <file> or --self-test")
    findings = audit_config(parse_trilium_text(Path(args.config).read_text(encoding="utf-8")))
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
