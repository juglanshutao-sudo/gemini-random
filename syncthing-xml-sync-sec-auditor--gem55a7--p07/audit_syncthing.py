#!/usr/bin/env python3
"""
P07: Syncthing Node config.xml Security Auditor
Batch: 20261231-gem-55a7 (gem55a7)
"""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def audit_xml(xml_text: str) -> list:
    root = ET.fromstring(xml_text)
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    gui = root.find("gui")
    if gui is not None and gui.attrib.get("enabled", "true").lower() == "true":
        addr = (gui.findtext("address") or "127.0.0.1:8384").strip()
        host = addr.rsplit(":", 1)[0].strip("[]") if ":" in addr else addr
        exposed = host.lower() not in {"localhost", "127.0.0.1", "::1"}
        tls = gui.attrib.get("tls", "false").lower() == "true"
        user = (gui.findtext("user") or "").strip()
        pw = (gui.findtext("password") or "").strip()
        apikey = (gui.findtext("apikey") or "").strip()

        if exposed and (not user or not pw):
            add("SYNC-GUI-OPEN-NOAUTH", "CRITICAL", f"GUI listens on '{addr}' without user/password authentication.",
                "Bind GUI to 127.0.0.1:8384 or configure strong GUI user + bcrypt password.")
        if exposed and not tls:
            add("SYNC-GUI-NO-TLS", "HIGH", f"Exposed GUI '{addr}' has tls='false'.",
                "Set <gui tls=\"true\"> or terminate TLS via reverse proxy.")
        if pw and not pw.startswith(("$2a$", "$2b$", "$2y$")):
            add("SYNC-GUI-PLAINTEXT-PASS", "HIGH", "GUI <password> does not appear to be a bcrypt hash ($2a/$2b/$2y).",
                "Set password via Syncthing GUI/CLI so it is stored as a bcrypt hash.")
        if (gui.findtext("insecureAdminAccess") or "false").lower() == "true":
            add("SYNC-INSECURE-ADMIN", "CRITICAL", "insecureAdminAccess=true allows unauthenticated remote GUI access.",
                "Set <insecureAdminAccess>false</insecureAdminAccess>.")
        if (gui.findtext("insecureSkipHostcheck") or "false").lower() == "true":
            add("SYNC-SKIP-HOSTCHECK", "HIGH", "insecureSkipHostcheck=true disables DNS rebinding protection.",
                "Set <insecureSkipHostcheck>false</insecureSkipHostcheck>.")
        if apikey and len(apikey) < 20:
            add("SYNC-WEAK-APIKEY", "MEDIUM", f"GUI <apikey> is shorter than 20 characters ({len(apikey)}).",
                "Regenerate a >= 32-character random API key.")

    # Auto-accept devices / folders
    for dev in root.findall("device"):
        if dev.attrib.get("autoAcceptFolders", "false").lower() == "true":
            add("SYNC-AUTO-ACCEPT-FOLDERS", "MEDIUM",
                f"Device '{dev.attrib.get('name', dev.attrib.get('id', '?'))}' has autoAcceptFolders='true'.",
                "Disable autoAcceptFolders to prevent untrusted peers from writing arbitrary folders.")

    return findings


def self_test() -> int:
    insecure = """<configuration version="37">
  <gui enabled="true" tls="false">
    <address>0.0.0.0:8384</address>
    <apikey>shortkey</apikey>
    <insecureAdminAccess>true</insecureAdminAccess>
    <insecureSkipHostcheck>true</insecureSkipHostcheck>
  </gui>
  <device id="DEV1" name="peer-a" autoAcceptFolders="true" />
</configuration>"""
    insecure_pw = """<configuration version="37">
  <gui enabled="true" tls="false">
    <address>:::8384</address>
    <user>admin</user>
    <password>plainpass</password>
    <apikey>shortkey</apikey>
    <insecureAdminAccess>true</insecureAdminAccess>
    <insecureSkipHostcheck>true</insecureSkipHostcheck>
  </gui>
  <device id="DEV1" name="peer-a" autoAcceptFolders="true" />
</configuration>"""
    hardened = """<configuration version="37">
  <gui enabled="true" tls="true">
    <address>127.0.0.1:8384</address>
    <user>syncadmin</user>
    <password>$2a$10$abcdefghijklmnopqrstuv123456789012345678901234567890</password>
    <apikey>k9xR4mQ7vL2pZ8wN5yB3cD6fG1hJ0kL9</apikey>
    <insecureAdminAccess>false</insecureAdminAccess>
    <insecureSkipHostcheck>false</insecureSkipHostcheck>
  </gui>
  <device id="DEV1" name="peer-a" autoAcceptFolders="false" />
</configuration>"""
    f1 = audit_xml(insecure)
    f2 = audit_xml(insecure_pw)
    f3 = audit_xml(hardened)
    assert len(f1) == 6, f"Expected 6, got {len(f1)}: {[x['id'] for x in f1]}"
    assert len(f2) == 6, f"Expected 6, got {len(f2)}: {[x['id'] for x in f2]}"
    assert len(f3) == 0, f"Expected 0, got {len(f3)}: {[x['id'] for x in f3]}"
    print(f"SYNCTHING SELF-TEST PASS: insecure_noauth={len(f1)}, insecure_plainpw={len(f2)}, hardened={len(f3)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Syncthing config.xml Security Auditor")
    ap.add_argument("config", nargs="?", help="Path to Syncthing config.xml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.config:
        ap.error("Provide config.xml path or --self-test")
    try:
        xml_text = Path(args.config).read_text(encoding="utf-8")
        findings = audit_xml(xml_text)
    except Exception as exc:
        print(f"ERROR: failed to parse XML {args.config}: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
