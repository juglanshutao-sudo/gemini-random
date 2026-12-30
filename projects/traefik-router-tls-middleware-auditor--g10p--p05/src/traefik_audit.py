"""Offline Traefik v2/v3 static & dynamic YAML security auditor CLI (V2 hardened)."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
import sys
from typing import Any, Dict, List
import yaml


def _lower_keys(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k).lower(): _lower_keys(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_lower_keys(v) for v in obj]
    return obj


def audit_traefik_config(raw_yaml: str) -> List[Dict[str, Any]]:
    try:
        docs = list(yaml.safe_load_all(raw_yaml))
    except yaml.YAMLError as exc:
        return [{"id": "TRF000", "severity": "ERROR", "message": f"Invalid YAML syntax: {exc}"}]
    findings: List[Dict[str, Any]] = []
    valid_doc = False
    for raw_doc in docs:
        if raw_doc is None:
            continue
        if not isinstance(raw_doc, dict):
            findings.append({"id": "TRF000", "severity": "ERROR", "message": "Top-level Traefik YAML must be a mapping."})
            continue
        valid_doc = True
        data = _lower_keys(raw_doc)

        # TRF001: api.insecure: true
        api = data.get("api")
        if isinstance(api, dict) and api.get("insecure") is True:
            findings.append({"id": "TRF001", "severity": "CRITICAL", "message": "api.insecure is true; exposes Traefik dashboard/API without auth."})

        # TRF002: providers.{docker,swarm}.exposedByDefault not false
        providers = data.get("providers")
        if isinstance(providers, dict):
            for pkey in ("docker", "swarm"):
                pcfg = providers.get(pkey)
                if isinstance(pcfg, dict) and pcfg.get("exposedbydefault", True) is not False:
                    findings.append({"id": "TRF002", "severity": "HIGH", "message": f"providers.{pkey}.exposedByDefault is not set to false."})

        # TRF003 & TRF004: entryPoints
        eps = data.get("entrypoints")
        if isinstance(eps, dict):
            for ep_name, ep in eps.items():
                if not isinstance(ep, dict):
                    continue
                fh = ep.get("forwardedheaders")
                if isinstance(fh, dict) and fh.get("insecure") is True:
                    findings.append({"id": "TRF003", "severity": "HIGH", "message": f"entryPoints.{ep_name}.forwardedHeaders.insecure is true."})
                addr = str(ep.get("address", "")).strip()
                if re.search(r":80(?:/tcp)?$", addr):
                    http_cfg = ep.get("http") if isinstance(ep.get("http"), dict) else {}
                    redir = http_cfg.get("redirections") if isinstance(http_cfg, dict) else None
                    ep_redir = redir.get("entrypoint") if isinstance(redir, dict) else None
                    valid_https = (
                        isinstance(ep_redir, dict)
                        and str(ep_redir.get("scheme", "")).lower() == "https"
                        and bool(str(ep_redir.get("to", "")).strip())
                    )
                    if not valid_https:
                        findings.append({"id": "TRF004", "severity": "MEDIUM", "message": f"entryPoints.{ep_name} listens on :80 without valid HTTPS redirection."})

        # TRF005: tls.options weak minVersion
        tls = data.get("tls")
        if isinstance(tls, dict):
            opts = tls.get("options")
            if isinstance(opts, dict):
                for opt_name, ocfg in opts.items():
                    if not isinstance(ocfg, dict):
                        continue
                    mv = str(ocfg.get("minversion", "")).lower()
                    if mv in ("versiontls10", "versiontls11", "versionssl30"):
                        findings.append({"id": "TRF005", "severity": "HIGH", "message": f"tls.options.{opt_name}.minVersion={ocfg.get('minversion')} allows deprecated TLS."})

        # TRF006 & TRF007: HTTP middlewares CORS & serversTransports
        http_dyn = data.get("http")
        if isinstance(http_dyn, dict):
            mws = http_dyn.get("middlewares")
            if isinstance(mws, dict):
                for mw_name, mw in mws.items():
                    if not isinstance(mw, dict):
                        continue
                    hdrs = mw.get("headers")
                    if isinstance(hdrs, dict):
                        origins = [str(o).strip() for o in (hdrs.get("accesscontrolalloworiginlist") or [])] if isinstance(hdrs.get("accesscontrolalloworiginlist"), list) else []
                        regexes = [str(o).strip() for o in (hdrs.get("accesscontrolalloworiginlistregex") or [])] if isinstance(hdrs.get("accesscontrolalloworiginlistregex"), list) else []
                        wildcard = ("*" in origins) or any(r in (".*", "^.*$", "https?://.*") for r in regexes)
                        if wildcard and hdrs.get("accesscontrolallowcredentials") is True:
                            findings.append({"id": "TRF006", "severity": "CRITICAL", "message": f"Middleware {mw_name} combines wildcard CORS with credentials."})
                        elif wildcard:
                            findings.append({"id": "TRF006", "severity": "MEDIUM", "message": f"Middleware {mw_name} uses wildcard CORS origin."})
            st = http_dyn.get("serverstransports")
            if isinstance(st, dict):
                for st_name, scfg in st.items():
                    if isinstance(scfg, dict) and scfg.get("insecureskipverify") is True:
                        findings.append({"id": "TRF007", "severity": "HIGH", "message": f"http.serversTransports.{st_name}.insecureSkipVerify is true."})

        # TRF008: top-level serversTransport.insecureSkipVerify
        top_st = data.get("serverstransport")
        if isinstance(top_st, dict) and top_st.get("insecureskipverify") is True:
            findings.append({"id": "TRF008", "severity": "HIGH", "message": "Global serversTransport.insecureSkipVerify is true."})

    if not valid_doc and not findings:
        return [{"id": "TRF000", "severity": "ERROR", "message": "Empty Traefik YAML document."}]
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
