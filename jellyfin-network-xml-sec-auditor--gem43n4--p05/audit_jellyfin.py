import argparse, ipaddress, json, sys
import xml.etree.ElementTree as ET
from pathlib import Path

def text_of(root: ET.Element, tag: str, default: str = "") -> str:
    el = root.find(tag)
    return (el.text or "").strip() if el is not None else default

def audit_network_xml(raw: str) -> dict:
    findings = []
    def add(fid, sev, msg, fix):
        findings.append({"id": fid, "severity": sev, "message": msg, "remediation": fix})
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        add("JF-000", "CRITICAL", f"Malformed XML: {e}", "Fix XML syntax in network.xml.")
        return {"score": 0, "finding_count": len(findings), "findings": findings}

    remote = text_of(root, "EnableRemoteAccess", "true").lower() == "true"
    req_https = text_of(root, "RequireHttps", "false").lower() == "true"
    en_https = text_of(root, "EnableHttps", "false").lower() == "true"
    upnp = text_of(root, "EnableUPnP", "false").lower() == "true"
    proxies = [ (c.text or "").strip() for c in root.findall("./KnownProxies/string") ]
    pub_addrs = [text_of(root, "PublishedServerUriBySubnet", "")] + [
        (c.text or "").strip() for c in root.findall("./PublishedServerUriBySubnet/string")
    ]
    pub_addr = " ".join(x for x in pub_addrs if x)
    cert_pw = text_of(root, "CertificatePassword", "")

    if remote and not req_https:
        add("JF-001", "HIGH", "EnableRemoteAccess=true while RequireHttps=false exposes remote sessions to cleartext HTTP.", "Set RequireHttps=true or enforce TLS at a trusted reverse proxy.")
    if req_https and not en_https and not proxies:
        add("JF-002", "MEDIUM", "RequireHttps=true without EnableHttps=true or KnownProxies configured.", "Enable HTTPS certificate or configure KnownProxies behind TLS reverse proxy.")
    if upnp:
        add("JF-003", "HIGH", "EnableUPnP=true automatically punches NAT port-forwarding rules on router.", "Disable EnableUPnP and manage ingress explicitly.")
    def _is_wild_proxy(p: str) -> bool:
        if p in {"*", "0.0.0.0", "::"}:
            return True
        try:
            return ipaddress.ip_network(p, strict=False).prefixlen == 0
        except ValueError:
            return False
    if any(_is_wild_proxy(p) for p in proxies):
        add("JF-004", "CRITICAL", "KnownProxies contains wildcard (* / 0.0.0.0/0), allowing X-Forwarded-For IP spoofing.", "Restrict KnownProxies to exact reverse-proxy IP addresses.")
    if cert_pw and not (cert_pw.startswith("${") and cert_pw.endswith("}")):
        add("JF-005", "HIGH", "Plaintext CertificatePassword stored in network.xml.", "Protect PKCS#12 file permissions or terminate TLS at reverse proxy.")
    if "http://" in pub_addr.lower():
        add("JF-006", "MEDIUM", "PublishedServerUriBySubnet advertises cleartext http:// URL.", "Use https:// for published server URIs.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}

def run_self_test():
    vuln = """<?xml version="1.0" encoding="utf-8"?>
<NetworkConfiguration>
  <EnableRemoteAccess>true</EnableRemoteAccess>
  <RequireHttps>false</RequireHttps>
  <EnableHttps>false</EnableHttps>
  <EnableUPnP>true</EnableUPnP>
  <CertificatePassword>mysecretpw</CertificatePassword>
  <KnownProxies><string>0.0.0.0/0</string></KnownProxies>
  <PublishedServerUriBySubnet>all=http://media.local</PublishedServerUriBySubnet>
</NetworkConfiguration>"""
    hard = """<?xml version="1.0" encoding="utf-8"?>
<NetworkConfiguration>
  <EnableRemoteAccess>true</EnableRemoteAccess>
  <RequireHttps>true</RequireHttps>
  <EnableHttps>false</EnableHttps>
  <EnableUPnP>false</EnableUPnP>
  <KnownProxies><string>127.0.0.1</string></KnownProxies>
  <PublishedServerUriBySubnet>all=https://media.example.com</PublishedServerUriBySubnet>
</NetworkConfiguration>"""
    rv, rh = audit_network_xml(vuln), audit_network_xml(hard)
    assert rv["finding_count"] >= 5 and rv["score"] < 30, f"Vuln failed: {rv}"
    assert rh["finding_count"] == 0 and rh["score"] == 100, f"Hard failed: {rh}"
    child_xml = "<NetworkConfiguration><EnableRemoteAccess>false</EnableRemoteAccess><PublishedServerUriBySubnet><string>all=http://lan.local</string></PublishedServerUriBySubnet></NetworkConfiguration>"
    assert any(f["id"] == "JF-006" for f in audit_network_xml(child_xml)["findings"]), "Child <string> regression failed"
    print("[PASS] Jellyfin network.xml auditor self-test (2/2 assertions)")

def main():
    ap = argparse.ArgumentParser(description="Jellyfin network.xml Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to network.xml")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test(); return
    if not args.file:
        ap.print_help(); sys.exit(2)
    print(json.dumps(audit_network_xml(Path(args.file).read_text(encoding="utf-8")), indent=2))

if __name__ == "__main__":
    main()
