"""Offline Apache Kafka server.properties Security & Durability Auditor CLI."""
import argparse
import json
import sys
from pathlib import Path


def parse_properties(text):
    props = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            props[k.strip()] = v.strip()
    return props


def audit_kafka_text(text):
    findings = []
    props = parse_properties(text)

    # KFK001: PLAINTEXT listener exposed
    listeners = props.get("listeners", "")
    sec_map = props.get("listener.security.protocol.map", "")
    if "PLAINTEXT://" in listeners.upper() or ":PLAINTEXT" in sec_map.upper():
        findings.append({
            "rule": "KFK001",
            "severity": "CRITICAL",
            "message": "PLAINTEXT listener protocol is configured; migrate to SSL or SASL_SSL.",
        })

    # KFK002: Missing ACL authorizer or allow.everyone.if.no.acl.found=true
    if not props.get("authorizer.class.name"):
        findings.append({
            "rule": "KFK002",
            "severity": "HIGH",
            "message": "authorizer.class.name is unset; Kafka ACL authorization is disabled.",
        })
    if props.get("allow.everyone.if.no.acl.found", "false").lower() == "true":
        findings.append({
            "rule": "KFK003",
            "severity": "CRITICAL",
            "message": "allow.everyone.if.no.acl.found=true grants open access to topics without explicit ACLs.",
        })

    # KFK004: unclean.leader.election.enable=true (data loss)
    if props.get("unclean.leader.election.enable", "false").lower() == "true":
        findings.append({
            "rule": "KFK004",
            "severity": "HIGH",
            "message": "unclean.leader.election.enable=true risks committed message loss during broker failover.",
        })

    # KFK005: auto.create.topics.enable=true (default true in Kafka)
    if props.get("auto.create.topics.enable", "true").lower() == "true":
        findings.append({
            "rule": "KFK005",
            "severity": "MEDIUM",
            "message": "auto.create.topics.enable is true/unset; disable to prevent rogue topic creation.",
        })

    # KFK006: min.insync.replicas < 2
    try:
        min_isr = int(props.get("min.insync.replicas", "1"))
        if min_isr < 2:
            findings.append({
                "rule": "KFK006",
                "severity": "MEDIUM",
                "message": f"min.insync.replicas={min_isr} (< 2) weakens durability guarantees under broker failure.",
            })
    except ValueError:
        findings.append({"rule": "KFK006", "severity": "MEDIUM", "message": "Invalid integer for min.insync.replicas."})

    # KFK007: deprecated ssl.enabled.protocols
    ssl_protos = {p.strip().upper() for p in props.get("ssl.enabled.protocols", "").split(",") if p.strip()}
    if ssl_protos.intersection({"TLSV1", "TLSV1.0", "TLSV1.1"}):
        findings.append({
            "rule": "KFK007",
            "severity": "HIGH",
            "message": f"ssl.enabled.protocols includes deprecated TLS 1.0/1.1: {props.get('ssl.enabled.protocols')}.",
        })

    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Apache Kafka server.properties Security Auditor")
    parser.add_argument("file")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    findings = audit_kafka_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
