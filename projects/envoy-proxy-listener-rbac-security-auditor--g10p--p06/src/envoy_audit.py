"""Offline Envoy Proxy YAML bootstrap/listener/cluster security auditor CLI (V2 hardened)."""
from __future__ import annotations
import argparse
import ipaddress
import json
import pathlib
import sys
from typing import Any, Dict, List
import yaml


def _is_wildcard_ip(addr: str) -> bool:
    s = str(addr).strip()
    if not s:
        return True
    try:
        return ipaddress.ip_address(s).is_unspecified
    except ValueError:
        return s in ("0.0.0.0", "::", "*")


def _has_wildcard_matcher(items: Any) -> bool:
    if not isinstance(items, list):
        return False
    for x in items:
        if not isinstance(x, dict):
            continue
        if x.get("any") is True:
            return True
        if isinstance(x.get("or_ids"), dict) and _has_wildcard_matcher(x["or_ids"].get("ids")):
            return True
        if isinstance(x.get("or_rules"), dict) and _has_wildcard_matcher(x["or_rules"].get("rules")):
            return True
        src_ip = x.get("source_ip") or x.get("direct_remote_ip")
        if isinstance(src_ip, dict) and src_ip.get("prefix_len") == 0:
            return True
    return False


def _audit_filter_chain(lname: str, fc_label: str, fc: Dict[str, Any], findings: List[Dict[str, Any]]) -> None:
    ts = fc.get("transport_socket")
    if not isinstance(ts, dict) or "tls" not in str(ts.get("name", "")).lower():
        findings.append({"id": "ENV002", "severity": "HIGH", "message": f"Listener {lname} {fc_label} lacks TLS transport_socket (got {ts.get('name') if isinstance(ts, dict) else 'none'})."})
    else:
        tc = ts.get("typed_config") if isinstance(ts.get("typed_config"), dict) else {}
        ctc = tc.get("common_tls_context") if isinstance(tc.get("common_tls_context"), dict) else {}
        params = ctc.get("tls_params") if isinstance(ctc.get("tls_params"), dict) else {}
        mv = str(params.get("tls_minimum_protocol_version", ""))
        if mv in ("TLSv1_0", "TLSv1_1"):
            findings.append({"id": "ENV003", "severity": "HIGH", "message": f"Listener {lname} {fc_label} allows weak tls_minimum_protocol_version={mv}."})

    filters = fc.get("filters") if isinstance(fc.get("filters"), list) else []
    for flt in filters:
        if not isinstance(flt, dict):
            continue
        tc = flt.get("typed_config") if isinstance(flt.get("typed_config"), dict) else {}
        if "http_filters" in tc or "route_config" in tc:
            if tc.get("use_remote_address") is False:
                findings.append({"id": "ENV004", "severity": "MEDIUM", "message": f"Listener {lname} {fc_label} sets use_remote_address: false."})
            hfs = tc.get("http_filters") if isinstance(tc.get("http_filters"), list) else []
            for hf in hfs:
                if not isinstance(hf, dict):
                    continue
                htc = hf.get("typed_config") if isinstance(hf.get("typed_config"), dict) else {}
                if "rules" in htc and "rbac" in str(hf.get("name", "")).lower():
                    rules = htc.get("rules") if isinstance(htc.get("rules"), dict) else {}
                    if str(rules.get("action", "")).upper() == "ALLOW":
                        policies = rules.get("policies") if isinstance(rules.get("policies"), dict) else {}
                        for pname, pval in policies.items():
                            if isinstance(pval, dict) and _has_wildcard_matcher(pval.get("principals")) and _has_wildcard_matcher(pval.get("permissions")):
                                findings.append({"id": "ENV005", "severity": "HIGH", "message": f"Listener {lname} RBAC policy '{pname}' allows any principal with any permission."})


def audit_envoy_config(raw_yaml: str) -> List[Dict[str, Any]]:
    try:
        data = yaml.safe_load(raw_yaml)
    except yaml.YAMLError as exc:
        return [{"id": "ENV000", "severity": "ERROR", "message": f"Invalid YAML syntax: {exc}"}]
    if not isinstance(data, dict):
        return [{"id": "ENV000", "severity": "ERROR", "message": "Top-level Envoy YAML must be a mapping."}]
    findings: List[Dict[str, Any]] = []

    admin = data.get("admin")
    if isinstance(admin, dict):
        admin_addr = admin.get("address")
        if isinstance(admin_addr, dict):
            if isinstance(admin_addr.get("pipe"), dict) and admin_addr["pipe"].get("path"):
                pass  # Unix domain socket admin interface is safe
            elif isinstance(admin_addr.get("socket_address"), dict):
                addr = admin_addr["socket_address"].get("address", "")
                if _is_wildcard_ip(str(addr)):
                    findings.append({"id": "ENV001", "severity": "CRITICAL", "message": f"Envoy admin interface bound to '{addr}'."})

    sr = data.get("static_resources")
    if not isinstance(sr, dict):
        return findings

    listeners = sr.get("listeners") if isinstance(sr.get("listeners"), list) else []
    for idx, lst in enumerate(listeners):
        if not isinstance(lst, dict):
            continue
        lname = str(lst.get("name", f"listener[{idx}]"))
        fcs = lst.get("filter_chains") if isinstance(lst.get("filter_chains"), list) else []
        for fc_i, fc in enumerate(fcs):
            if isinstance(fc, dict):
                _audit_filter_chain(lname, f"filter_chain[{fc_i}]", fc, findings)
        dfc = lst.get("default_filter_chain")
        if isinstance(dfc, dict):
            _audit_filter_chain(lname, "default_filter_chain", dfc, findings)

    clusters = sr.get("clusters") if isinstance(sr.get("clusters"), list) else []
    for idx, cl in enumerate(clusters):
        if not isinstance(cl, dict):
            continue
        cname = str(cl.get("name", f"cluster[{idx}]"))
        ts = cl.get("transport_socket")
        if isinstance(ts, dict):
            tc = ts.get("typed_config") if isinstance(ts.get("typed_config"), dict) else {}
            ctc = tc.get("common_tls_context") if isinstance(tc.get("common_tls_context"), dict) else {}
            vc = ctc.get("validation_context") if isinstance(ctc.get("validation_context"), dict) else {}
            cvc = ctc.get("combined_validation_context") if isinstance(ctc.get("combined_validation_context"), dict) else {}
            dvc = cvc.get("default_validation_context") if isinstance(cvc.get("default_validation_context"), dict) else {}
            if str(vc.get("trust_chain_verification", "")) == "ACCEPT_UNTRUSTED" or str(dvc.get("trust_chain_verification", "")) == "ACCEPT_UNTRUSTED":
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
