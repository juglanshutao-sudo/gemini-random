#!/usr/bin/env python3
"""
P10: Kavita Self-Hosted Ebook/Manga Server (appsettings.json / .env) Security Auditor
Batch: 20261231-gem-60f3 (gem60f3) — V3 Hardened
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_SECRETS = {"", "super secret unguessable key", "changeme", "secret", "kavita", "password", "123456"}
TRUE_STRS = {"true", "1", "yes", "on"}


def _as_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    return str(val or "").strip().lower() in TRUE_STRS


def _is_non_loopback_http(host: str) -> bool:
    if not host or not host.lower().startswith("http://"):
        return False
    try:
        u = urlparse(host)
        return (u.hostname or "").lower() not in LOOPBACK
    except ValueError:
        return False


def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export\s+", "", line)
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if v and v[0] in ("'", '"'):
            q = v[0]
            i, out = 1, []
            while i < len(v):
                if q == '"' and v[i] == "\\" and i + 1 < len(v):
                    out.append(v[i + 1])
                    i += 2
                    continue
                if v[i] == q:
                    break
                out.append(v[i])
                i += 1
            v = "".join(out)
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        env[k] = v
    return env


def parse_input(text: str) -> dict:
    s = text.strip()
    if s.startswith("{"):
        obj = json.loads(s)
        if not isinstance(obj, dict):
            raise ValueError("JSON root must be an object")
        return obj
    return parse_env(text)


def _extract_log_level(low: dict) -> str:
    log_cfg = low.get("logging")
    if isinstance(log_cfg, dict):
        log_low = {str(k).lower(): v for k, v in log_cfg.items()}
        ll = log_low.get("loglevel")
        if isinstance(ll, dict):
            ll_low = {str(k).lower(): v for k, v in ll.items()}
            return str(ll_low.get("default", "Information") or "Information").strip().lower()
        if isinstance(ll, str):
            return ll.strip().lower()
        return "information"
    return str(low.get("log_level", "Information") or "Information").strip().lower()


def audit_config(cfg: dict) -> list:
    if not isinstance(cfg, dict):
        raise ValueError("Configuration root must be a JSON object or .env mapping")
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    low = {str(k).lower(): v for k, v in cfg.items()}

    tok = str(low.get("tokenkey", low.get("token_key", "")) or "").strip()
    if tok.lower() in WEAK_SECRETS or len(tok) < 64:
        add("KAV-WEAK-TOKENKEY", "CRITICAL", f"TokenKey is default/weak or < 64 chars (len={len(tok)}).",
            "Generate a >= 64-byte CSPRNG TokenKey for JWT signing.")

    ip_addr = str(low.get("ipaddresses", low.get("ip_addresses", "127.0.0.1")) or "127.0.0.1").strip()
    if any(x.strip() in {"0.0.0.0", "::", "*"} for x in ip_addr.split(",")):
        add("KAV-OPEN-BIND", "MEDIUM", f"IpAddresses='{ip_addr}' binds Kavita directly to all interfaces.",
            "Bind to 127.0.0.1 behind a TLS reverse proxy unless direct LAN exposure is intended.")

    host = str(low.get("hostname", low.get("base_url", "")) or "").strip()
    non_loopback_http = _is_non_loopback_http(host)
    if non_loopback_http:
        add("KAV-HTTP-HOST", "HIGH", f"HostName uses plaintext HTTP ('{host}').",
            "Serve Kavita over HTTPS and set HostName to https://...")

    if _as_bool(low.get("allowopds", low.get("enableopds", False))) and non_loopback_http:
        add("KAV-OPDS-HTTP", "HIGH", "OPDS feed enabled over non-loopback plaintext HTTP exposes API keys in transit.",
            "Require HTTPS before enabling OPDS.")

    if _as_bool(low.get("oidc_auto_login", low.get("oidcautologin", False))) and not _as_bool(
        low.get("oidc_disable_password_auth", False)
    ):
        add("KAV-OIDC-MIXED", "LOW", "OIDC auto-login enabled alongside local password auth.",
            "Review whether local password fallback should be restricted.")

    log_lvl = _extract_log_level(low)
    if log_lvl in {"debug", "trace"}:
        add("KAV-DEBUG-LOG", "LOW", f"LogLevel='{log_lvl}' may log sensitive JWT/session details.",
            "Use Information or Warning log level in production.")

    if _as_bool(low.get("swagger_enabled", low.get("enableswagger", False))):
        add("KAV-SWAGGER-OPEN", "MEDIUM", "Swagger API explorer is enabled in production.",
            "Disable Swagger on public-facing Kavita instances.")

    return findings


def self_test() -> int:
    bad_json = json.dumps({
        "TokenKey": "super secret unguessable key",
        "IpAddresses": "0.0.0.0,::",
        "HostName": "HTTP://books.example.com",
        "EnableOpds": True,
        "OidcAutoLogin": True,
        "EnableSwagger": True,
        "Logging": {"LogLevel": "Debug"},
    })
    good_json = json.dumps({
        "TokenKey": "9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6f5a4b3c2d1e0f9a8b",
        "IpAddresses": "127.0.0.1",
        "HostName": "http://localhost:5000",
        "EnableOpds": True,
        "EnableSwagger": False,
        "Logging": {"loglevel": {"default": "Information"}},
    })
    lower_log_json = json.dumps({
        "TokenKey": "9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c8d7e6f5a4b3c2d1e0f9a8b",
        "Logging": {"loglevel": {"default": "debug"}},
    })
    fb = audit_config(parse_input(bad_json))
    fg = audit_config(parse_input(good_json))
    fl = audit_config(parse_input(lower_log_json))
    assert len(fb) == 7, f"Expected 7, got {len(fb)}: {[x['id'] for x in fb]}"
    assert len(fg) == 0, f"Expected 0 (loopback OPDS allowed), got {len(fg)}: {[x['id'] for x in fg]}"
    assert [x["id"] for x in fl] == ["KAV-DEBUG-LOG"], f"Expected KAV-DEBUG-LOG, got {[x['id'] for x in fl]}"
    print(f"KAVITA SELF-TEST PASS: insecure={len(fb)}, hardened={len(fg)}, lower_log={len(fl)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Kavita Security Auditor")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.config:
        ap.error("Provide config path or --self-test")
    try:
        cfg = parse_input(Path(args.config).read_text(encoding="utf-8"))
        findings = audit_config(cfg)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
