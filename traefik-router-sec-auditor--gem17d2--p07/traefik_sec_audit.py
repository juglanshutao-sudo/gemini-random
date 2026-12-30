#!/usr/bin/env python3
"""Traefik Static/Dynamic Router Security Auditor (YAML & TOML AST-based).
Rules:
  TRF-001: Insecure dashboard/API enabled (api.insecure == true)
  TRF-002: Docker provider exposedByDefault: true
  TRF-003: serversTransport.insecureSkipVerify: true
  TRF-004: Weak TLS minVersion (VersionTLS10 / VersionTLS11)
  TRF-005: HTTP (:80 / 0.0.0.0:80 / [::]:80) entryPoint missing per-entryPoint HTTPS redirect
  TRF-006: Missing HSTS (stsSeconds >= 15768000) or contentTypeNosniff security middleware headers
"""
import argparse, json, re, sys, tomllib
from pathlib import Path
import yaml

def _load_doc(text: str, hint: str = "") -> dict:
    if hint.endswith(".toml") or re.search(r"^\s*\[[A-Za-z0-9_.\-]+\]\s*$", text, re.M):
        try:
            return tomllib.loads(text)
        except Exception:
            pass
    doc = yaml.safe_load(text)
    return doc if isinstance(doc, dict) else {}

def _walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            yield p, k, v
            yield from _walk(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk(v, f"{path}[{i}]")

def audit_traefik(text: str, filename: str = "") -> list[dict]:
    findings = []
    doc = _load_doc(text, filename)

    # TRF-001: exact api.insecure == True (not api.other.insecure)
    api = doc.get("api")
    if isinstance(api, dict) and api.get("insecure") is True:
        findings.append({"rule": "TRF-001", "severity": "CRITICAL", "location": "api.insecure", "message": "api.insecure is true; dashboard/API is exposed without auth."})

    # TRF-002: providers.docker.exposedByDefault == True
    docker = (doc.get("providers") or {}).get("docker") if isinstance(doc.get("providers"), dict) else None
    if isinstance(docker, dict) and docker.get("exposedByDefault") is True:
        findings.append({"rule": "TRF-002", "severity": "HIGH", "location": "providers.docker.exposedByDefault", "message": "Docker provider exposedByDefault=true auto-exposes all containers."})

    # TRF-003 & TRF-004 & TRF-006 via tree walk
    has_hsts = False
    has_nosniff = False
    for path, k, v in _walk(doc):
        kl = str(k).lower()
        if kl == "insecureskipverify" and v is True:
            findings.append({"rule": "TRF-003", "severity": "HIGH", "location": path, "message": "insecureSkipVerify=true disables backend TLS certificate validation."})
        elif kl == "minversion" and str(v) in ("VersionTLS10", "VersionTLS11"):
            findings.append({"rule": "TRF-004", "severity": "HIGH", "location": path, "message": f"Weak TLS minVersion '{v}'; require VersionTLS12 or VersionTLS13."})
        elif kl == "stsseconds" and isinstance(v, int) and v >= 15768000:
            has_hsts = True
        elif kl == "contenttypenosniff" and v is True:
            has_nosniff = True

    # TRF-005: Per-entryPoint :80 redirect check
    eps = doc.get("entryPoints") or doc.get("entrypoints") or {}
    if isinstance(eps, dict):
        for ep_name, ep_cfg in eps.items():
            if not isinstance(ep_cfg, dict):
                continue
            addr = str(ep_cfg.get("address", "")).strip()
            if re.search(r":80(?:/tcp)?$", addr):
                redir = (((ep_cfg.get("http") or {}).get("redirections") or {}).get("entryPoint") or {})
                scheme = str(redir.get("scheme", "")).lower() if isinstance(redir, dict) else ""
                if scheme != "https":
                    findings.append({"rule": "TRF-005", "severity": "MEDIUM", "location": f"entryPoints.{ep_name}", "message": f"HTTP entryPoint '{ep_name}' ({addr}) lacks HTTPS redirection."})

    if not (has_hsts and has_nosniff):
        findings.append({"rule": "TRF-006", "severity": "LOW", "location": "http.middlewares", "message": "Missing security headers middleware (stsSeconds >= 15768000 and contentTypeNosniff: true)."})
    return findings

def self_test():
    bad_yaml = """
api:
  insecure: true
providers:
  docker:
    exposedByDefault: true
serversTransport:
  insecureSkipVerify: true
tls:
  options:
    default:
      minVersion: VersionTLS11
entryPoints:
  web:
    address: "0.0.0.0:80"
  other:
    address: ":8080"
    http:
      redirections:
        entryPoint:
          to: websecure
          scheme: https
"""
    f_bad = audit_traefik(bad_yaml, "traefik.yml")
    rules = {f["rule"] for f in f_bad}
    assert rules == {"TRF-001", "TRF-002", "TRF-003", "TRF-004", "TRF-005", "TRF-006"}, f"Missing rules: {rules}"

    good_toml = """
[api]
  dashboard = true
[api.other]
  insecure = true
[providers.docker]
  exposedByDefault = false
[entryPoints.web]
  address = ":80"
  [entryPoints.web.http.redirections.entryPoint]
    to = "websecure"
    scheme = "https"
[tls.options.default]
  minVersion = "VersionTLS12"
[http.middlewares.sec.headers]
  stsSeconds = 31536000
  contentTypeNosniff = true
"""
    f_good = audit_traefik(good_toml, "traefik.toml")
    assert f_good == [], f"Expected 0 findings on hardened TOML, got {f_good}"
    print(json.dumps({"status": "PASS", "bad_findings": len(f_bad), "good_findings": 0}, indent=2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.config:
        ap.error("Provide a Traefik config path or --self-test")
    p = Path(args.config)
    findings = audit_traefik(p.read_text(), p.name)
    print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)

if __name__ == "__main__":
    main()
