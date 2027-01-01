#!/usr/bin/env python3
"""Offline security configuration auditor for Dockge Docker Compose stack manager (.env / compose.yaml)."""
import argparse
import json
import re


def audit_compose(yaml_text: str) -> dict:
    findings = []
    if re.search(r"/(?:var/)?run/docker\.sock", yaml_text):
        findings.append({
            "id": "DKG-001",
            "severity": "HIGH",
            "rule": "DockerSocket",
            "message": "Direct Docker socket (/var/run/docker.sock or /run/docker.sock) mount grants host root-equivalent control even if marked :ro (Docker API writes are not blocked by :ro).",
            "remediation": "Restrict network exposure (bind 127.0.0.1 + reverse proxy SSO) or use a scoped Docker socket proxy.",
        })

    for m in re.finditer(r'^\s*-\s*["\']?(?:(0\.0\.0\.0|\[::\]):)?(\d+):(\d+)(?:/(?:tcp|udp))?["\']?(?:\s+#.*)?$', yaml_text, re.M):
        bind_host = m.group(1) or "0.0.0.0 (implicit)"
        findings.append({
            "id": "DKG-002",
            "severity": "HIGH",
            "rule": "PortBinding",
            "message": f"Port {m.group(2)}:{m.group(3)} binds to {bind_host}, exposing Dockge UI directly on all interfaces.",
            "remediation": f"Bind loopback only: '127.0.0.1:{m.group(2)}:{m.group(3)}' behind a TLS reverse proxy.",
        })

    if re.search(r"privileged:\s*true", yaml_text, re.I):
        findings.append({"id": "DKG-003", "severity": "CRITICAL", "rule": "Privileged", "message": "privileged: true disables container isolation.", "remediation": "Remove privileged: true; Dockge does not require privileged mode."})

    if re.search(r'image:\s*["\']?louislam/dockge(?:(?::(?:latest|1))?(?=["\']?(?:\s|#|$)))', yaml_text):
        findings.append({"id": "DKG-004", "severity": "LOW", "rule": "ImagePin", "message": "Floating or untagged Dockge image (louislam/dockge, :latest, or :1) used instead of exact version or sha256 digest.", "remediation": "Pin to an explicit semantic version or digest (e.g. louislam/dockge:1.4.2)."})

    if re.search(r'DOCKGE_STACKS_DIR\s*[:=]\s*["\']?/["\']?(?:\s+#.*)?\s*$', yaml_text, re.M) or re.search(r'-\s*["\']?/:/opt/stacks', yaml_text):
        findings.append({"id": "DKG-005", "severity": "CRITICAL", "rule": "StacksDir", "message": "Mounting host root '/' into stacks directory exposes entire host filesystem.", "remediation": "Scope DOCKGE_STACKS_DIR to a dedicated directory like /opt/stacks."})

    if re.search(r'network_mode:\s*["\']?host["\']?', yaml_text, re.I):
        findings.append({"id": "DKG-006", "severity": "HIGH", "rule": "HostNetwork", "message": "network_mode: host bypasses Docker network isolation.", "remediation": "Use a dedicated bridge network."})

    if not re.search(r"restart:\s*(unless-stopped|always|on-failure)", yaml_text):
        findings.append({"id": "DKG-007", "severity": "INFO", "rule": "RestartPolicy", "message": "No restart policy configured.", "remediation": "Add restart: unless-stopped."})

    if re.search(r'(PASSWORD|SECRET|TOKEN)\s*[:=]\s*["\']?(admin|password|123456|changeme)["\']?(?=\s|#|$)', yaml_text, re.I):
        findings.append({"id": "DKG-008", "severity": "CRITICAL", "rule": "WeakSecret", "message": "Weak hardcoded credential found in environment variables.", "remediation": "Use strong random secrets stored in restricted .env (chmod 600) or Docker secrets."})

    penalties = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5, "INFO": 1}
    score = max(0, 100 - sum(penalties.get(f["severity"], 0) for f in findings))
    return {"app": "Dockge", "score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    insecure = """services:
  dockge:
    image: louislam/dockge:latest
    privileged: true
    network_mode: host
    ports:
      - 5001:5001
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - /:/opt/stacks
    environment:
      - DOCKGE_STACKS_DIR=/
      - ADMIN_PASSWORD=changeme
"""
    r_bad = audit_compose(insecure)
    assert r_bad["score"] == 0 and r_bad["finding_count"] >= 7, f"Bad: {r_bad}"

    edge = """services:
  dockge:
    image: "louislam/dockge"
    restart: unless-stopped
    ports:
      - "0.0.0.0:5001:5001"
    volumes:
      - /run/docker.sock:/var/run/docker.sock:ro
    environment:
      - DOCKGE_STACKS_DIR="/" # root mount
      - ADMIN_PASSWORD="changeme"
"""
    r_edge = audit_compose(edge)
    edge_ids = {f["id"] for f in r_edge["findings"]}
    assert {"DKG-001", "DKG-002", "DKG-004", "DKG-005", "DKG-008"}.issubset(edge_ids), f"Edge missed: {edge_ids}"

    hardened = """services:
  dockge:
    image: louislam/dockge:1.4.2
    restart: unless-stopped
    ports:
      - "127.0.0.1:5001:5001"
    volumes:
      - ./data:/app/data
      - /opt/stacks:/opt/stacks
    environment:
      - DOCKGE_STACKS_DIR=/opt/stacks
"""
    r_good = audit_compose(hardened)
    assert r_good["score"] == 100 and r_good["finding_count"] == 0, f"Good: {r_good}"
    print(f"DOCKGE AUDITOR SELF-TEST PASS: insecure_score={r_bad['score']} ({r_bad['finding_count']} findings), edge_caught={len(edge_ids)}, hardened_score={r_good['score']}")


def main():
    ap = argparse.ArgumentParser(description="Audit Dockge compose.yaml/.env security.")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide compose.yaml/.env path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        print(json.dumps(audit_compose(fh.read()), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
