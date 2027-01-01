#!/usr/bin/env python3
"""Static security auditor for Traccar traccar.xml server configuration."""
import json
import re
import sys
import xml.etree.ElementTree as ET

WEAK_PW = {"root", "admin", "traccar", "password", "123456", "changeme", "secret"}

def parse_traccar_xml(text):
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", text, re.IGNORECASE):
        raise ValueError("XML DOCTYPE/ENTITY declarations are rejected to prevent XXE/billion-laughs DoS.")
    root = ET.fromstring(text)
    props = {}
    for entry in root.findall(".//entry"):
        k = entry.attrib.get("key")
        if k:
            props[k.strip()] = (entry.text or "").strip()
    return props

def audit_traccar_xml(text):
    try:
        props = parse_traccar_xml(text)
    except (ET.ParseError, ValueError) as e:
        return {"score": 0, "findings": [{"id": "TRC-000", "severity": "HIGH", "message": f"Invalid or unsafe XML: {e}", "remediation": "Provide well-formed traccar.xml without DOCTYPE/ENTITY."}], "entry_count": 0}
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    if "database.password" in props:
        db_pw = props["database.password"]
        if db_pw == "" or db_pw.lower() in WEAK_PW or len(db_pw) < 12:
            add("TRC-001", "CRITICAL", f"Empty or weak database.password configured (len={len(db_pw)}).", "Use a >=16-char database password managed outside version control.")

    db_url = props.get("database.url", "").lower()
    if any(tok in db_url for tok in ("usessl=false", "allowpublickeyretrieval=true", "sslmode=disable", "verifyservercertificate=false")):
        add("TRC-002", "HIGH", "database.url disables TLS/certificate verification or enables allowPublicKeyRetrieval=true.", "Require TLS (sslmode=verify-full or useSSL=true&verifyServerCertificate=true) and remove allowPublicKeyRetrieval.")

    if props.get("web.origin", "") == "*":
        add("TRC-003", "HIGH", "Wildcard web.origin='*' permits cross-origin API access to GPS telemetry.", "Restrict web.origin to the exact dashboard HTTPS origin.")

    if props.get("registration.enabled", "").lower() == "true":
        add("TRC-004", "HIGH", "Open user self-registration (registration.enabled=true) is enabled.", "Disable registration.enabled unless public signup is intended with rate limits.")

    if props.get("logger.level", "").lower() in ("all", "finest", "finer"):
        add("TRC-005", "MEDIUM", f"Verbose logger.level={props.get('logger.level')} logs raw GPS coordinates and device identifiers.", "Set logger.level to info or warning in production.")

    if props.get("web.console", "").lower() == "true":
        add("TRC-006", "CRITICAL", "Embedded H2 web.console=true exposes direct SQL console access.", "Disable web.console in production.")

    web_addr = props.get("web.address", "")
    st_raw = props.get("web.sessionTimeout", "")
    bad_timeout = (st_raw == "")
    if st_raw != "":
        try:
            bad_timeout = int(st_raw) <= 0
        except ValueError:
            bad_timeout = True
    if web_addr in ("0.0.0.0", "::", "[::]") and bad_timeout:
        add("TRC-007", "LOW", "Public web.address bind without a valid positive web.sessionTimeout.", "Set web.sessionTimeout (e.g., 1800) and terminate TLS at a reverse proxy.")

    score = max(0, 100 - sum({"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "findings": findings, "entry_count": len(props)}

def run_tests():
    bad = """<?xml version="1.0" encoding="UTF-8"?>
<properties>
  <entry key="database.url">jdbc:mysql://localhost:3306/traccar?useSSL=false&amp;allowPublicKeyRetrieval=true</entry>
  <entry key="database.password">traccar</entry>
  <entry key="web.origin">*</entry>
  <entry key="registration.enabled">true</entry>
  <entry key="logger.level">all</entry>
  <entry key="web.console">true</entry>
  <entry key="web.address">[::]</entry>
  <entry key="web.sessionTimeout">0</entry>
</properties>"""
    r_bad = audit_traccar_xml(bad)
    ids = {f["id"] for f in r_bad["findings"]}
    assert ids == {"TRC-001","TRC-002","TRC-003","TRC-004","TRC-005","TRC-006","TRC-007"}, f"Got {ids}"

    r_xxe = audit_traccar_xml('<!DOCTYPE foo [<!ENTITY xxe "bar">]><properties/>')
    assert r_xxe["findings"][0]["id"] == "TRC-000"

    good = """<?xml version="1.0" encoding="UTF-8"?>
<properties>
  <entry key="database.url">jdbc:postgresql://db.internal:5432/traccar?sslmode=verify-full</entry>
  <entry key="database.password">X9!mQ4#vL2$pW8@kR5zN</entry>
  <entry key="web.origin">https://gps.fleet.example.com</entry>
  <entry key="registration.enabled">false</entry>
  <entry key="logger.level">info</entry>
  <entry key="web.console">false</entry>
  <entry key="web.address">127.0.0.1</entry>
  <entry key="web.sessionTimeout">1800</entry>
</properties>"""
    r_good = audit_traccar_xml(good)
    assert r_good["findings"] == [] and r_good["score"] == 100
    print(f"PASS Traccar auditor: bad_findings={len(r_bad['findings'])}, xxe_blocked=True, good_score={r_good['score']}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "--test":
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            print(json.dumps(audit_traccar_xml(f.read()), indent=2))
    else:
        run_tests()
