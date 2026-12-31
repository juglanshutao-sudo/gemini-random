#!/usr/bin/env python3
"""SearXNG Self-Hosted Metasearch Engine settings.yml Security Configuration Auditor."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse
import yaml

SEV_WEIGHT = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
DEFAULT_SECRETS = {"", "ultrasecretkey", "changeme", "secret", "searxng", "change_this_to_a_real_secret"}

def as_bool(val: Any, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    if val is None or val == "":
        return default
    v = str(val).strip().lower()
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    return default

def is_local_host(host: str | None) -> bool:
    if not host:
        return False
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1")

def is_local_cache_host(host: str | None) -> bool:
    if not host:
        return True
    h = host.strip().lower().strip("[]")
    return h in ("localhost", "127.0.0.1", "::1", "redis", "valkey")

def audit_config(cfg: Dict[str, Any]) -> Dict[str, object]:
    if not isinstance(cfg, dict):
        cfg = {}
    findings: List[Dict[str, str]] = []
    def add(rule: str, sev: str, key: str, msg: str, fix: str) -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg, "remediation": fix})

    server = cfg.get("server") if isinstance(cfg.get("server"), dict) else {}
    general = cfg.get("general") if isinstance(cfg.get("general"), dict) else {}
    outgoing = cfg.get("outgoing") if isinstance(cfg.get("outgoing"), dict) else {}
    redis = cfg.get("redis") if isinstance(cfg.get("redis"), dict) else {}
    valkey = cfg.get("valkey") if isinstance(cfg.get("valkey"), dict) else {}

    # 1. Secret key
    skey = str(server.get("secret_key", "") or "").strip()
    if skey.lower() in DEFAULT_SECRETS or len(skey) < 32 or len(set(skey)) < 8:
        add("SXNG-001", "CRITICAL", "server.secret_key",
            "server.secret_key is default ('ultrasecretkey'), empty, or shorter than 32 characters.",
            "Generate a 32-byte hex key via `openssl rand -hex 32` for server.secret_key.")

    # 2. Outgoing TLS verification
    if not as_bool(outgoing.get("verify"), True):
        add("SXNG-002", "CRITICAL", "outgoing.verify",
            "outgoing.verify is false; TLS certificate verification for upstream search engines is disabled.",
            "Remove outgoing.verify or set outgoing.verify: true.")

    # 3. Debug mode
    if as_bool(general.get("debug"), False) or as_bool(server.get("debug"), False):
        add("SXNG-003", "HIGH", "general.debug",
            "Debug mode is enabled, risking stack-trace and secret disclosure.",
            "Set general.debug: false and server.debug: false.")

    # 4. Rate limiter
    limiter_on = as_bool(server.get("limiter"), False)
    if not limiter_on:
        sev = "HIGH" if as_bool(server.get("public_instance"), False) else "MEDIUM"
        add("SXNG-004", sev, "server.limiter",
            "server.limiter is disabled; bots can abuse your instance and trigger upstream IP bans.",
            "Enable server.limiter: true with Redis/Valkey backend.")

    # 5. HTTP method GET vs POST
    method = str(server.get("method", "POST") or "POST").upper()
    if method == "GET":
        add("SXNG-005", "MEDIUM", "server.method",
            "server.method is GET, leaking user search queries into reverse-proxy logs and Referer headers.",
            "Set server.method: POST to keep queries out of URLs.")

    # 6. base_url HTTPS check
    burl = str(server.get("base_url", "") or "")
    if burl and burl.lower() != "false":
        try:
            u = urlparse(burl)
            if u.scheme == "http" and not is_local_host(u.hostname):
                add("SXNG-006", "HIGH", "server.base_url",
                    f"server.base_url '{burl}' uses plaintext HTTP for external host.",
                    "Use https:// in server.base_url behind a TLS reverse proxy.")
        except ValueError:
            add("SXNG-006", "MEDIUM", "server.base_url", "server.base_url is malformed.", "Fix URL syntax.")

    # 7. Bind address exposure
    bind = str(server.get("bind_address", "127.0.0.1") or "")
    if bind in ("0.0.0.0", "::") and not limiter_on:
        add("SXNG-007", "HIGH", "server.bind_address",
            f"Bound to wildcard '{bind}' while server.limiter is disabled.",
            "Bind to 127.0.0.1 behind a reverse proxy and enable server.limiter: true.")

    # 8. Redis / Valkey remote auth & TLS
    rurl = str(valkey.get("url") or redis.get("url") or "")
    if rurl and rurl.lower() != "false":
        try:
            ru = urlparse(rurl)
            if not is_local_cache_host(ru.hostname):
                if not ru.password:
                    add("SXNG-008", "HIGH", "valkey.url / redis.url",
                        f"Remote Redis/Valkey host '{ru.hostname}' has no password in URL.",
                        "Require authentication in redis/valkey URL.")
                if ru.scheme != "rediss":
                    add("SXNG-009", "MEDIUM", "valkey.url / redis.url",
                        f"Remote Redis/Valkey host '{ru.hostname}' uses unencrypted scheme '{ru.scheme}'.",
                        "Use rediss:// (TLS) for non-local Redis/Valkey connections.")
        except ValueError:
            add("SXNG-008", "MEDIUM", "valkey.url / redis.url", "Redis/Valkey URL is malformed.", "Fix URL syntax.")

    # 9. Image proxy SSRF / abuse warning without limiter
    if as_bool(server.get("image_proxy"), False) and not limiter_on:
        add("SXNG-010", "MEDIUM", "server.image_proxy",
            "server.image_proxy is enabled without server.limiter, increasing bandwidth/SSRF abuse risk.",
            "Enable server.limiter: true or disable image_proxy if not required.")

    penalty = sum(SEV_WEIGHT.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - penalty)
    return {
        "tool": "searxng-yml-metasearch-sec-auditor",
        "score": score,
        "status": "PASS" if score >= 80 and not any(f["severity"] == "CRITICAL" for f in findings) else "FAIL",
        "finding_count": len(findings),
        "findings": findings,
    }

def self_test() -> None:
    bad = """
general:
  debug: true
server:
  secret_key: "ultrasecretkey"
  bind_address: "0.0.0.0"
  limiter: false
  public_instance: true
  image_proxy: true
  method: "GET"
  base_url: "http://search.example.com"
outgoing:
  verify: false
redis:
  url: "redis://10.1.2.3:6379/0"
"""
    rb = audit_config(yaml.safe_load(bad))
    rules = {f["rule"] for f in rb["findings"]}
    for must in ("SXNG-001", "SXNG-002", "SXNG-003", "SXNG-004", "SXNG-005", "SXNG-006", "SXNG-007", "SXNG-008", "SXNG-009", "SXNG-010"):
        assert must in rules, f"Missing {must}: {rules}"
    assert rb["status"] == "FAIL"

    good = """
general:
  debug: false
server:
  secret_key: "a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90"
  bind_address: "127.0.0.1"
  limiter: true
  public_instance: false
  image_proxy: true
  method: "POST"
  base_url: "https://search.example.com"
outgoing:
  verify: true
valkey:
  url: "rediss://:SuperSecretValkeyPass@valkey.internal.example.com:6379/0"
"""
    rg = audit_config(yaml.safe_load(good))
    assert rg["finding_count"] == 0 and rg["score"] == 100 and rg["status"] == "PASS", rg
    print(f"SEARXNG SELF-TEST PASS: bad_findings={rb['finding_count']} bad_score={rb['score']} ok_score={rg['score']}")

def main() -> None:
    ap = argparse.ArgumentParser(description="Audit SearXNG settings.yml security configuration")
    ap.add_argument("yaml_file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.yaml_file:
        ap.error("Provide yaml_file or --self-test")
    try:
        cfg = yaml.safe_load(Path(args.yaml_file).read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        print(json.dumps({"tool": "searxng-yml-metasearch-sec-auditor", "status": "ERROR", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
    res = audit_config(cfg)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["status"] == "PASS" else 1)

if __name__ == "__main__":
    main()
