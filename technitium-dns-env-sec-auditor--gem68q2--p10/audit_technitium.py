#!/usr/bin/env python3
"""Static security auditor for Technitium DNS Server .env / Docker configurations."""
import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path

WEAK_PASSWORDS = {"", "admin", "password", "changeme", "technitium", "dns", "123456", "root"}
SAFE_RECURSION = {"allowonlyforprivatenetworks", "usespecifiednetworkacl", "deny"}
ENCRYPTED_PROTOCOLS = {"tls", "https", "quic"}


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
        env[k.strip().upper()] = val
    return env


def is_truthy(val: str) -> bool:
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


def audit_config(env: dict) -> list:
    findings = []

    pw_file = env.get("DNS_SERVER_ADMIN_PASSWORD_FILE", "").strip()
    pw = env.get("DNS_SERVER_ADMIN_PASSWORD", "").strip()
    if not pw_file:
        if pw.lower() in WEAK_PASSWORDS or len(pw) < 14:
            findings.append({
                "id": "TD-01",
                "severity": "CRITICAL",
                "key": "DNS_SERVER_ADMIN_PASSWORD",
                "message": "Admin password is missing, default, or shorter than 14 characters (and no PASSWORD_FILE secret is configured).",
                "remediation": "Mount a >= 20-char random password via DNS_SERVER_ADMIN_PASSWORD_FILE."
            })

    rec = env.get("DNS_SERVER_RECURSION", "").strip().lower()
    if rec == "allow" or (rec and rec not in SAFE_RECURSION):
        findings.append({
            "id": "TD-02",
            "severity": "CRITICAL",
            "key": "DNS_SERVER_RECURSION",
            "message": f"DNS_SERVER_RECURSION='{env.get('DNS_SERVER_RECURSION')}' risks creating an open DNS resolver (DNS amplification DDoS vector).",
            "remediation": "Set DNS_SERVER_RECURSION=AllowOnlyForPrivateNetworks or UseSpecifiedNetworkACL."
        })

    https_on = is_truthy(env.get("DNS_SERVER_WEB_SERVICE_ENABLE_HTTPS", "false"))
    web_addrs = env.get("DNS_SERVER_WEB_SERVICE_LOCAL_ADDRESSES", "0.0.0.0").strip().lower()
    def _is_non_loopback_bind(addr: str) -> bool:
        a = addr.strip().strip("[]")
        if a in ("", "0.0.0.0", "::"):
            return True
        if a == "localhost":
            return False
        try:
            return not ipaddress.ip_address(a).is_loopback
        except ValueError:
            return True
    if not https_on and any(_is_non_loopback_bind(a) for a in web_addrs.split(",")):
        findings.append({
            "id": "TD-03",
            "severity": "HIGH",
            "key": "DNS_SERVER_WEB_SERVICE_ENABLE_HTTPS",
            "message": f"Admin web console listens on '{web_addrs}' with HTTPS disabled.",
            "remediation": "Enable DNS_SERVER_WEB_SERVICE_ENABLE_HTTPS=true or bind web service strictly to 127.0.0.1."
        })

    if https_on and "DNS_SERVER_WEB_SERVICE_HTTP_TO_HTTPS_REDIRECT" in env and not is_truthy(env["DNS_SERVER_WEB_SERVICE_HTTP_TO_HTTPS_REDIRECT"]):
        findings.append({
            "id": "TD-04",
            "severity": "MEDIUM",
            "key": "DNS_SERVER_WEB_SERVICE_HTTP_TO_HTTPS_REDIRECT",
            "message": "HTTP-to-HTTPS redirect is disabled for the admin web console.",
            "remediation": "Set DNS_SERVER_WEB_SERVICE_HTTP_TO_HTTPS_REDIRECT=true."
        })

    fwd = env.get("DNS_SERVER_FORWARDERS", "").strip()
    fwd_proto = env.get("DNS_SERVER_FORWARDER_PROTOCOL", "Udp").strip().lower()
    if fwd and fwd_proto not in ENCRYPTED_PROTOCOLS:
        findings.append({
            "id": "TD-05",
            "severity": "HIGH",
            "key": "DNS_SERVER_FORWARDER_PROTOCOL",
            "message": f"Upstream forwarders '{fwd}' use unencrypted protocol '{fwd_proto}'.",
            "remediation": "Switch DNS_SERVER_FORWARDER_PROTOCOL to Tls, Https, or Quic."
        })

    if "DNS_SERVER_QNAME_MINIMIZATION" in env and not is_truthy(env["DNS_SERVER_QNAME_MINIMIZATION"]):
        findings.append({
            "id": "TD-06",
            "severity": "MEDIUM",
            "key": "DNS_SERVER_QNAME_MINIMIZATION",
            "message": "QNAME minimization (RFC 9156) is disabled, leaking full query names to root/TLD servers.",
            "remediation": "Set DNS_SERVER_QNAME_MINIMIZATION=true."
        })

    if is_truthy(env.get("DNS_SERVER_OPTIONAL_PROTOCOL_DNS_OVER_HTTP", "false")):
        findings.append({
            "id": "TD-07",
            "severity": "HIGH",
            "key": "DNS_SERVER_OPTIONAL_PROTOCOL_DNS_OVER_HTTP",
            "message": "Unencrypted DNS-over-HTTP (cleartext DoH) is enabled.",
            "remediation": "Disable cleartext DNS-over-HTTP and use DNS-over-HTTPS (TLS) or DNS-over-TLS/QUIC."
        })

    return findings


def self_test() -> None:
    vuln_env = """
    DNS_SERVER_ADMIN_PASSWORD=admin
    DNS_SERVER_RECURSION=Allow
    DNS_SERVER_WEB_SERVICE_LOCAL_ADDRESSES=0.0.0.0
    DNS_SERVER_WEB_SERVICE_ENABLE_HTTPS=false
    DNS_SERVER_FORWARDERS=1.1.1.1,8.8.8.8
    DNS_SERVER_FORWARDER_PROTOCOL=Udp
    DNS_SERVER_QNAME_MINIMIZATION=false
    DNS_SERVER_OPTIONAL_PROTOCOL_DNS_OVER_HTTP=true
    """
    vf = audit_config(parse_env_text(vuln_env))
    v_ids = {f["id"] for f in vf}
    assert v_ids == {"TD-01", "TD-02", "TD-03", "TD-05", "TD-06", "TD-07"}, f"Unexpected {v_ids}"

    hard_env = """
    DNS_SERVER_ADMIN_PASSWORD_FILE=/run/secrets/dns_admin_pw
    DNS_SERVER_RECURSION=AllowOnlyForPrivateNetworks
    DNS_SERVER_WEB_SERVICE_LOCAL_ADDRESSES=127.0.0.1
    DNS_SERVER_WEB_SERVICE_ENABLE_HTTPS=true
    DNS_SERVER_WEB_SERVICE_HTTP_TO_HTTPS_REDIRECT=true
    DNS_SERVER_FORWARDERS=https://cloudflare-dns.com/dns-query
    DNS_SERVER_FORWARDER_PROTOCOL=Https
    DNS_SERVER_QNAME_MINIMIZATION=true
    DNS_SERVER_OPTIONAL_PROTOCOL_DNS_OVER_HTTP=false
    """
    hf = audit_config(parse_env_text(hard_env))
    assert hf == [], f"Expected 0 findings on hardened config, got {hf}"
    edge_env = 'DNS_SERVER_ADMIN_PASSWORD_FILE=/run/secrets/pw\nDNS_SERVER_WEB_SERVICE_ENABLE_HTTPS="true" # comment\nDNS_SERVER_WEB_SERVICE_HTTP_TO_HTTPS_REDIRECT=false\n'
    ef = audit_config(parse_env_text(edge_env))
    assert {"TD-04"}.issubset({f["id"] for f in ef}), f"Expected TD-04, got {ef}"
    lan_env = 'DNS_SERVER_ADMIN_PASSWORD_FILE=/run/secrets/pw\nDNS_SERVER_WEB_SERVICE_LOCAL_ADDRESSES=192.168.1.10\nDNS_SERVER_WEB_SERVICE_ENABLE_HTTPS=false\n'
    assert {"TD-03"}.issubset({f["id"] for f in audit_config(parse_env_text(lan_env))})
    print(f"TECHNITIUM DNS AUDITOR SELF-TEST PASS: vuln_findings={len(vf)}, hardened_findings=0")


def main():
    ap = argparse.ArgumentParser(description="Audit Technitium DNS Server .env security settings.")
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
