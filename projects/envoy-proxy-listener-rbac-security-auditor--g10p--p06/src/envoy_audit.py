"""Offline Envoy Proxy YAML bootstrap/listener/cluster security auditor CLI."""
from __future__ import annotations
import argparse
import json
import pathlib
import sys
from typing import Any, Dict, List
import yaml


def audit_envoy_config(raw_yaml: str) -> List[Dict[str, Any]]:
    data = yaml.safe_load(raw_yaml)
    if not isinstance(data, dict):
        return [{"id": "ENV000", "severity": "ERROR", "message": "Top-level Envoy YAML must be a mapping."}]
    findings: List[Dict[str, Any]] = []

    # ENV001: admin interface bound to 0.0.0.0 or ::
    admin = data.get("admin")
    if isinstance(admin, dict):
        addr = ((admin.get("address") or {}).get("socket_address") or {}).get("address", "")
        if str(addr) in ("0.0.0.0", "::", ""):
            findings.append({"id": "ENV001", "severity": "CRITICAL", "message": f"Envoy admin interface bound to '{addr}' (should be 127.0.0.1 or unix socket)."})

    sr = data.get("static_resources") or {}
    if not isinstance(sr, dict):
        return findings

    # Listeners audit
    for idx, lst in enumerate(sr.get("listeners") or []):
        if not isinstance(lst, dict):
            continue
        lname = lst.get("name", f"listener[{idx}]")
        for fc_i, fc in enumerate(lst.get("filter_chains") or []):
            if not isinstance(fc, dict):
                continue
            ts = fc.get("transport_socket")
            if not ts:
                findings.append({"id": "ENV002", "severity": "HIGH", "message": f"Listener {lname} filter_chain[{fc_i}] has no transport_socket TLS termination."})
            elif isinstance(ts, dict):
                tc = ts.get("typed_config") or {}
                if isinstance(tc, dict):
                    params = (tc.get("common_tls_context") or {}).get("tls_params") or {}
                    mv = str(params.get("tls_minimum_protocol_version", ""))
                    if mv in ("TLSv1_0", "TLSv1_1"):
                        findings.append({"id": "ENV003", "severity": "HIGH", "message": f"Listener {lname} allows weak tls_minimum_protocol_version={mv}."})

            for flt in fc.get("filters") or []:
                if not isinstance(flt, dict):
                    continue
                tc = flt.get("typed_config") or {}
                if not isinstance(tc, dict):
                    continue
                # HTTP connection manager checks
                if "http_filters" in tc or "route_config" in tc:
                    if tc.get("use_remote_address") is False:
                        findings.append({"id": "ENV004", "severity": "MEDIUM", "message": f"Listener {lname} sets use_remote_address: false; X-Forwarded-For spoofing risk."})
                    for hf in tc.get("http_filters") or []:
                        if not isinstance(hf, dict):
                            continue
                        htc = hf.get("typed_config") or {}
                        if isinstance(htc, dict) and "rules" in htc and "rbac" in str(hf.get("name", "")).lower():
                            rules = htc.get("rules") or {}
                            if isinstance(rules, dict) and str(rules.get("action", "")).upper() == "ALLOW":
                                policies = rules.get("policies") or {}
                                if isinstance(policies, dict):
                                    for pname, pval in policies.items():
                                        if not isinstance(pval, dict):
                                            continue
                                        princs = pval.get("principals") or []
                                        perms = pval.get("permissions") or []
                                        if any(isinstance(x, dict) and x.get("any") is True for x in princs) and any(isinstance(x, dict) and x.get("any") is True for x in perms):
                                            findings.append({"id": "ENV005", "severity": "HIGH", "message": f"Listener {lname} RBAC policy '{pname}' allows any principal with any permission."})

    # Clusters TLS verification audit
    for idx, cl in enumerate(sr.get("clusters") or []):
        if not isinstance(cl, dict):
            continue
        cname = cl.get("name", f"cluster[{idx}]")
        ts = cl.get("transport_socket")
        if isinstance(ts, dict):
            tc = ts.get("typed_config") or {}
            if isinstance(tc, dict):
                vc = (tc.get("common_tls_context") or {}).get("validation_context") or {}
                if isinstance(vc, dict) and str(vc.get("trust_chain_verification", "")) == "ACCEPT_UNTRUSTED":
                    findings.append({"id": "ENV006", "severity": "CRITICAL", "message": f"Cluster {cname} sets trust_chain_verification: ACCEPT_UNTRUSTED."})

    return findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Offline Envoy Proxy YAML security auditor")
    ap.add_argument("config", type=pathlib.Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_envoy_config(args.config.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"file": str(args.config), "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
