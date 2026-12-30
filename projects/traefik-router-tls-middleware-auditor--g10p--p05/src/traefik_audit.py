"""Offline Traefik v2/v3 static & dynamic YAML security auditor CLI."""
from __future__ import annotations
import argparse
import json
import pathlib
import sys
from typing import Any, Dict, List
import yaml


def audit_traefik_config(raw_yaml: str) -> List[Dict[str, Any]]:
    data = yaml.safe_load(raw_yaml)
    if not isinstance(data, dict):
        return [{"id": "TRF000", "severity": "ERROR", "message": "Top-level Traefik YAML must be a mapping."}]
    findings: List[Dict[str, Any]] = []

    # TRF001: api.insecure: true
    api = data.get("api")
    if isinstance(api, dict) and api.get("insecure") is True:
        findings.append({"id": "TRF001", "severity": "CRITICAL", "message": "api.insecure is true; exposes Traefik dashboard/API without auth on port 8080."})

    # TRF002: providers.docker.exposedByDefault not false
    providers = data.get("providers")
    if isinstance(providers, dict):
        for pkey in ("docker", "swarm"):
            pcfg = providers.get(pkey)
            if isinstance(pcfg, dict) and pcfg.get("exposedByDefault", True) is not False:
                findings.append({"id": "TRF002", "severity": "HIGH", "message": f"providers.{pkey}.exposedByDefault is not set to false; all containers are auto-exposed."})

    # TRF003: entryPoints forwardedHeaders.insecure: true
    eps = data.get("entryPoints")
    if isinstance(eps, dict):
        for ep_name, ep in eps.items():
            if not isinstance(ep, dict):
                continue
            fh = ep.get("forwardedHeaders")
            if isinstance(fh, dict) and fh.get("insecure") is True:
                findings.append({"id": "TRF003", "severity": "HIGH", "message": f"entryPoints.{ep_name}.forwardedHeaders.insecure is true; allows X-Forwarded-* spoofing."})
            # Check port 80 without HTTP->HTTPS redirection
            addr = str(ep.get("address", ""))
            if addr.endswith(":80"):
                http_cfg = ep.get("http") or {}
                redir = http_cfg.get("redirections") if isinstance(http_cfg, dict) else None
                if not redir:
                    findings.append({"id": "TRF004", "severity": "MEDIUM", "message": f"entryPoints.{ep_name} listens on :80 without HTTP-to-HTTPS redirection."})

    # TRF005: tls.options weak minVersion
    tls = data.get("tls")
    if isinstance(tls, dict):
        opts = tls.get("options")
        if isinstance(opts, dict):
            for opt_name, ocfg in opts.items():
                if not isinstance(ocfg, dict):
                    continue
                mv = str(ocfg.get("minVersion", ""))
                if mv in ("VersionTLS10", "VersionTLS11", "VersionSSL30"):
                    findings.append({"id": "TRF005", "severity": "HIGH", "message": f"tls.options.{opt_name}.minVersion={mv} allows deprecated TLS protocol."})

    # TRF006 & TRF007: HTTP middlewares wildcard CORS + insecure serversTransport
    http_dyn = data.get("http")
    if isinstance(http_dyn, dict):
        mws = http_dyn.get("middlewares")
        if isinstance(mws, dict):
            for mw_name, mw in mws.items():
                if not isinstance(mw, dict):
                    continue
                hdrs = mw.get("headers")
                if isinstance(hdrs, dict):
                    origins = hdrs.get("accessControlAllowOriginList") or []
                    if isinstance(origins, list) and "*" in origins and hdrs.get("accessControlAllowCredentials") is True:
                        findings.append({"id": "TRF006", "severity": "CRITICAL", "message": f"Middleware {mw_name} combines wildcard CORS '*' with accessControlAllowCredentials: true."})
                    elif isinstance(origins, list) and "*" in origins:
                        findings.append({"id": "TRF006", "severity": "MEDIUM", "message": f"Middleware {mw_name} uses wildcard accessControlAllowOriginList '*'."})
        st = http_dyn.get("serversTransports")
        if isinstance(st, dict):
            for st_name, scfg in st.items():
                if isinstance(scfg, dict) and scfg.get("insecureSkipVerify") is True:
                    findings.append({"id": "TRF007", "severity": "HIGH", "message": f"http.serversTransports.{st_name}.insecureSkipVerify is true; disables upstream TLS verification."})

    # TRF008: top-level serversTransport.insecureSkipVerify
    top_st = data.get("serversTransport")
    if isinstance(top_st, dict) and top_st.get("insecureSkipVerify") is True:
        findings.append({"id": "TRF007", "severity": "HIGH", "message": "Global serversTransport.insecureSkipVerify is true; disables upstream TLS verification."})

    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Offline Traefik YAML security auditor")
    ap.add_argument("config", type=pathlib.Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_traefik_config(args.config.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"file": str(args.config), "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
