#!/usr/bin/env python3
"""Static security auditor for changedetection.io .env / Docker configurations."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "changeme", "password", "admin", "secret", "test", "123456", "changedetection"}


def parse_env_text(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export ") or line.startswith("export\t"):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        key = k.strip().upper()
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
        env[key] = val
    return env


def is_truthy(val: str) -> bool:
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


def safe_urlparse(url: str):
    try:
        return urlparse(url.strip())
    except ValueError:
        return None


def audit_config(env: dict) -> list:
    findings = []

    if is_truthy(env.get("ALLOW_FILE_URI", "false")):
        findings.append({
            "id": "CD-01",
            "severity": "CRITICAL",
            "key": "ALLOW_FILE_URI",
            "message": "ALLOW_FILE_URI is enabled, permitting local file:// reads (LFI/SSRF risk).",
            "remediation": "Set ALLOW_FILE_URI=false unless strictly isolated in a single-tenant sandbox."
        })

    if is_truthy(env.get("DISABLE_AUTH", "false")):
        findings.append({
            "id": "CD-02",
            "severity": "CRITICAL",
            "key": "DISABLE_AUTH",
            "message": "DISABLE_AUTH is enabled, exposing watchlists and notification credentials without login.",
            "remediation": "Set DISABLE_AUTH=false and configure SALTED_PASS or reverse-proxy SSO."
        })
    elif "SALTED_PASS" in env and (env["SALTED_PASS"].strip().lower() in WEAK_SECRETS or len(env["SALTED_PASS"].strip()) < 12):
        findings.append({
            "id": "CD-02",
            "severity": "HIGH",
            "key": "SALTED_PASS",
            "message": "SALTED_PASS is explicitly set to an empty or weak value.",
            "remediation": "Configure a strong salted password hash or remove the weak override."
        })

    base_url = env.get("BASE_URL", "").strip()
    if base_url:
        parsed = safe_urlparse(base_url)
        if not parsed or not parsed.scheme or not parsed.hostname:
            findings.append({
                "id": "CD-03",
                "severity": "HIGH",
                "key": "BASE_URL",
                "message": f"BASE_URL '{base_url}' is malformed and may break origin/redirect checks.",
                "remediation": "Set BASE_URL to a valid https:// origin."
            })
        elif parsed.scheme.lower() == "http" and parsed.hostname.lower() not in LOOPBACK_HOSTS:
            findings.append({
                "id": "CD-03",
                "severity": "HIGH",
                "key": "BASE_URL",
                "message": f"BASE_URL uses cleartext http:// on non-loopback host '{parsed.hostname}'.",
                "remediation": "Serve changedetection.io over HTTPS and update BASE_URL to https://."
            })

    for drv_key in ("PLAYWRIGHT_DRIVER_URL", "WEBDRIVER_URL"):
        drv = env.get(drv_key, "").strip()
        if drv:
            parsed = safe_urlparse(drv)
            if not parsed or not parsed.scheme or not parsed.hostname:
                findings.append({
                    "id": "CD-04",
                    "severity": "HIGH",
                    "key": drv_key,
                    "message": f"{drv_key} is malformed.",
                    "remediation": f"Provide a valid wss:// or https:// URL for {drv_key}."
                })
            elif parsed.scheme.lower() in ("ws", "http") and parsed.hostname.lower() not in LOOPBACK_HOSTS:
                qs = parse_qs(parsed.query or "", keep_blank_values=True)
                has_token = any(v.strip() for k, vals in qs.items() if k.lower() == "token" for v in vals)
                if not has_token and not parsed.password:
                    findings.append({
                        "id": "CD-04",
                        "severity": "CRITICAL",
                        "key": drv_key,
                        "message": f"{drv_key} uses unencrypted {parsed.scheme}:// to non-loopback host '{parsed.hostname}' without authentication.",
                        "remediation": "Use wss:///https:// or private loopback/internal network with an access token."
                    })
                else:
                    findings.append({
                        "id": "CD-04",
                        "severity": "HIGH",
                        "key": drv_key,
                        "message": f"{drv_key} sends driver credentials over cleartext {parsed.scheme}:// to non-loopback host '{parsed.hostname}'.",
                        "remediation": "Upgrade transport to wss:// or https:// so driver tokens are encrypted in transit."
                    })

    listen_host = env.get("LISTEN_HOST", "").strip().lower()
    if listen_host in ("0.0.0.0", "::") and not is_truthy(env.get("USE_X_SETTINGS", "0")):
        findings.append({
            "id": "CD-05",
            "severity": "HIGH",
            "key": "LISTEN_HOST",
            "message": f"LISTEN_HOST={listen_host} binds all interfaces without USE_X_SETTINGS=1 reverse-proxy hardening.",
            "remediation": "Bind to 127.0.0.1 behind a TLS reverse proxy or enable USE_X_SETTINGS=1."
        })

    api_key = env.get("API_KEY", "").strip()
    if "API_KEY" in env and (api_key.lower() in WEAK_SECRETS or len(api_key) < 16):
        findings.append({
            "id": "CD-06",
            "severity": "HIGH",
            "key": "API_KEY",
            "message": "API_KEY is default or shorter than 16 characters.",
            "remediation": "Generate a >= 32-character cryptographically random API_KEY."
        })

    workers_raw = env.get("FETCH_WORKERS", "").strip()
    if workers_raw:
        try:
            workers = int(workers_raw)
            if workers > 50 or workers < 1:
                findings.append({
                    "id": "CD-07",
                    "severity": "MEDIUM",
                    "key": "FETCH_WORKERS",
                    "message": f"FETCH_WORKERS={workers} is out of safe operational range (1..50).",
                    "remediation": "Keep FETCH_WORKERS between 2 and 20 to avoid resource exhaustion."
                })
        except ValueError:
            findings.append({
                "id": "CD-07",
                "severity": "MEDIUM",
                "key": "FETCH_WORKERS",
                "message": f"FETCH_WORKERS='{workers_raw}' is not an integer.",
                "remediation": "Set FETCH_WORKERS to a positive integer (e.g., 10)."
            })

    if "HIDE_REFERER" in env and not is_truthy(env.get("HIDE_REFERER", "true")):
        findings.append({
            "id": "CD-08",
            "severity": "MEDIUM",
            "key": "HIDE_REFERER",
            "message": "HIDE_REFERER is disabled, leaking internal watch URLs in outbound Referer headers.",
            "remediation": "Set HIDE_REFERER=true."
        })

    return findings


def self_test() -> None:
    vuln_env = """
    ALLOW_FILE_URI=true # dangerous
    DISABLE_AUTH="true"
    BASE_URL=http://watch.example.com
    PLAYWRIGHT_DRIVER_URL=ws://browser.example.com:3000/
    LISTEN_HOST=0.0.0.0
    API_KEY=changeme
    FETCH_WORKERS=120
    HIDE_REFERER=false
    """
    vf = audit_config(parse_env_text(vuln_env))
    v_ids = {f["id"] for f in vf}
    expected = {"CD-01", "CD-02", "CD-03", "CD-04", "CD-05", "CD-06", "CD-07", "CD-08"}
    assert v_ids == expected, f"Expected {expected}, got {v_ids}"

    hard_env = """
    ALLOW_FILE_URI=false
    DISABLE_AUTH=false
    BASE_URL=https://watch.example.com
    PLAYWRIGHT_DRIVER_URL=wss://browser.example.com:3000/?token=9f8e7d6c5b4a3210
    LISTEN_HOST=127.0.0.1
    USE_X_SETTINGS=1
    API_KEY=8f2a9c4b1e7d6f3a0c5b8e2d9a1f4c7b
    FETCH_WORKERS=10
    HIDE_REFERER=true
    """
    hf = audit_config(parse_env_text(hard_env))
    assert hf == [], f"Expected 0 findings on hardened config, got {hf}"
    edge_env = 'DISABLE_AUTH="true" # trailing comment\nPLAYWRIGHT_DRIVER_URL=ws://browser.example.com:3000/?token=\n'
    ef = audit_config(parse_env_text(edge_env))
    assert {"CD-02", "CD-04"}.issubset({f["id"] for f in ef}), f"Edge cases missed: {ef}"
    print(f"CHANGEDETECTION AUDITOR SELF-TEST PASS: vuln_findings={len(vf)}, hardened_findings=0")


def main():
    ap = argparse.ArgumentParser(description="Audit changedetection.io .env security settings.")
    ap.add_argument("--env", help="Path to .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in fixture tests")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.env:
        ap.error("Provide --env <file> or --self-test")
    findings = audit_config(parse_env_text(Path(args.env).read_text(encoding="utf-8")))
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
