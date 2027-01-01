#!/usr/bin/env python3
"""Blocky (config.yml) DNS Proxy & Ad-Blocker Security Auditor."""
import json, sys
from pathlib import Path
import yaml

def _iter_ports(val):
    if val is None:
        return []
    if isinstance(val, list):
        return [str(x).strip() for x in val if x is not None]
    return [str(val).strip()]

def _is_wildcard_bind(port_str: str) -> bool:
    p = port_str.strip()
    return p.isdigit() or p.startswith(":") or p.startswith("0.0.0.0:") or p.startswith("[::]:")

def _is_encrypted_upstream(u: str) -> bool:
    su = u.strip().lower()
    return su.startswith("https://") or su.startswith("tcp-tls:")

def audit_blocky_yaml(text: str) -> dict:
    cfg = yaml.safe_load(text) or {}
    if not isinstance(cfg, dict):
        raise ValueError("Blocky config root must be a YAML mapping")
    findings = []
    def add(rule_id, sev, msg, fix):
        findings.append({"id": rule_id, "severity": sev, "message": msg, "remediation": fix})

    # BK-001: Unencrypted DNS upstreams (groups + legacy default)
    upstreams = cfg.get("upstreams", {})
    plain_upstreams = []
    if isinstance(upstreams, dict):
        groups = upstreams.get("groups", {})
        if isinstance(groups, dict):
            for _, items in groups.items():
                for u in (items or []):
                    su = str(u).strip()
                    if not _is_encrypted_upstream(su):
                        plain_upstreams.append(su)
        if isinstance(upstreams.get("default"), list):
            for u in upstreams["default"]:
                su = str(u).strip()
                if not _is_encrypted_upstream(su):
                    plain_upstreams.append(su)
    if plain_upstreams:
        add("BK-001", "HIGH", f"Unencrypted upstream DNS resolvers detected: {', '.join(plain_upstreams[:4])}.", "Use DoH (https://...) or DoT (tcp-tls:...) upstreams to prevent ISP/MITM DNS snooping.")

    # BK-002: Publicly bound HTTP API / metrics port (supports scalar or list & IPv6 [::]:)
    ports = cfg.get("ports", {}) if isinstance(cfg.get("ports"), dict) else {}
    http_ports = _iter_ports(ports.get("http", cfg.get("httpPort")))
    bad_http = [hp for hp in http_ports if _is_wildcard_bind(hp)]
    if bad_http:
        add("BK-002", "HIGH", f"Blocky HTTP API/metrics port ({', '.join(bad_http)}) binds all interfaces without authentication.", "Bind HTTP port to 127.0.0.1:4000 or protect behind an authenticated reverse proxy.")

    # BK-003: DNS port bound on wildcard interface
    dns_ports = _iter_ports(ports.get("dns", cfg.get("port")))
    bad_dns = [dp for dp in dns_ports if _is_wildcard_bind(dp)]
    if bad_dns:
        add("BK-003", "MEDIUM", f"DNS listener ({', '.join(bad_dns)}) listens on all interfaces; verify firewall blocks WAN UDP/53 to prevent open-resolver amplification.", "Bind DNS listener to LAN/VPN interface IP (e.g. 192.168.1.2:53) or enforce strict firewall ingress rules.")

    # BK-004: Cleartext http:// denylist/allowlist URLs
    blocking = cfg.get("blocking", {}) if isinstance(cfg.get("blocking"), dict) else {}
    http_lists = []
    for sec in ("denylists", "blackLists", "allowlists", "whiteLists"):
        d = blocking.get(sec, {})
        if isinstance(d, dict):
            for _, urls in d.items():
                for u in (urls or []):
                    if isinstance(u, str) and u.strip().lower().startswith("http://"):
                        http_lists.append(u.strip())
    if http_lists:
        add("BK-004", "HIGH", f"Cleartext http:// blocklist URLs ({len(http_lists)}) allow MITM tampering of DNS rules.", "Switch all denylist/allowlist URLs to https://.")

    # BK-005: Unbounded query log retention (guard bool subclass of int)
    qlog = cfg.get("queryLog", {}) if isinstance(cfg.get("queryLog"), dict) else {}
    if qlog.get("type") and str(qlog.get("type")).lower() != "none":
        ret = qlog.get("logRetentionDays")
        ret_int = None
        if isinstance(ret, bool):
            ret_int = -1
        elif isinstance(ret, int):
            ret_int = ret
        elif isinstance(ret, str) and ret.strip().isdigit():
            ret_int = int(ret.strip())
        if ret is None or ret_int is None or ret_int <= 0 or ret_int > 30:
            add("BK-005", "MEDIUM", f"queryLog enabled (type={qlog.get('type')}) with unbounded/invalid retention (logRetentionDays={ret}).", "Set queryLog.logRetentionDays between 1 and 30 days to minimize PII exposure.")

    # BK-006: EDNS Client Subnet (ECS) privacy leakage
    if isinstance(cfg.get("ecs"), dict) and cfg["ecs"].get("useAsClient") is True:
        add("BK-006", "LOW", "ECS forwarding enabled; client subnet metadata may be exposed to upstream resolvers.", "Disable ecs.useAsClient unless CDN geolocation accuracy is strictly required.")

    # BK-007: Unencrypted bootstrapDns (supports str, list, dict)
    bstrap = cfg.get("bootstrapDns")
    bstrap_items = []
    if isinstance(bstrap, str):
        bstrap_items = [bstrap]
    elif isinstance(bstrap, list):
        for item in bstrap:
            if isinstance(item, str):
                bstrap_items.append(item)
            elif isinstance(item, dict) and item.get("upstream"):
                bstrap_items.append(str(item["upstream"]))
    elif isinstance(bstrap, dict) and bstrap.get("upstream"):
        bstrap_items = [str(bstrap["upstream"])]
    bad_bstrap = [b for b in bstrap_items if not _is_encrypted_upstream(b)]
    if bad_bstrap:
        add("BK-007", "LOW", f"bootstrapDns ({', '.join(bad_bstrap[:3])}) uses plaintext UDP/TCP.", "Prefer DoT/DoH or trusted local recursive resolver for bootstrapDns.")

    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}

def _self_test():
    insecure = """
ports:
  dns:
    - 192.168.10.2:53
    - "[::]:53"
  http:
    - "[::]:4000"
upstreams:
  groups:
    default:
      - 8.8.8.8
      - 1.1.1.1
bootstrapDns:
  - upstream: udp:9.9.9.9
blocking:
  denylists:
    ads:
      - http://mirror.example.com/hosts.txt
queryLog:
  type: mysql
  logRetentionDays: true
ecs:
  useAsClient: true
"""
    r1 = audit_blocky_yaml(insecure)
    ids1 = {f["id"] for f in r1["findings"]}
    assert ids1 == {"BK-001", "BK-002", "BK-003", "BK-004", "BK-005", "BK-006", "BK-007"}, ids1

    hardened = """
ports:
  dns: 192.168.10.2:53
  http: 127.0.0.1:4000
upstreams:
  groups:
    default:
      - https://dns.quad9.net/dns-query
      - tcp-tls:1.1.1.1:853
bootstrapDns:
  - upstream: tcp-tls:9.9.9.9:853
blocking:
  denylists:
    ads:
      - https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts
queryLog:
  type: csv
  logRetentionDays: 7
"""
    r2 = audit_blocky_yaml(hardened)
    assert r2["total_findings"] == 0 and r2["score"] == 100, r2
    print(f"BLOCKY_SELFTEST_PASS insecure_score={r1['score']} findings={r1['total_findings']} hardened_score={r2['score']}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        _self_test()
    elif len(sys.argv) > 1:
        print(json.dumps(audit_blocky_yaml(Path(sys.argv[1]).read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
    else:
        _self_test()
