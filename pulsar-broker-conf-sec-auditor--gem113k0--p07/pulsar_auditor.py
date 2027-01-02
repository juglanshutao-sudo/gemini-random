#!/usr/bin/env python3
"""Offline security auditor for Apache Pulsar broker.conf (Java properties format)."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
from typing import Any

def parse_properties(text: str) -> dict[str, str]:
    props: dict[str, str] = {}
    buf = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not buf and (not line or line.startswith("#") or line.startswith("!")):
            continue
        trailing_bs = len(line) - len(line.rstrip("\\"))
        if trailing_bs % 2 == 1:
            buf += line[:-1]
            continue
        full = buf + line
        buf = ""
        m = re.match(r"^([^=:\s]+)(?:\s*[=:]\s*|\s+)(.*)$", full)
        if m:
            props[m.group(1).strip()] = m.group(2).strip()
    if buf:
        m = re.match(r"^([^=:\s]+)(?:\s*[=:]\s*|\s+)(.*)$", buf)
        if m:
            props[m.group(1).strip()] = m.group(2).strip()
    return props

def _bool(props: dict[str, str], key: str, default: bool = False) -> bool:
    if key not in props or props[key] == "":
        return default
    return props[key].strip().lower() in {"true", "1", "yes"}

def audit_pulsar(conf_text: str) -> dict[str, Any]:
    p = parse_properties(conf_text)
    findings: list[dict[str, str]] = []

    def add(rule_id: str, severity: str, title: str, detail: str, remediation: str) -> None:
        findings.append({"rule_id": rule_id, "severity": severity, "title": title, "detail": detail, "remediation": remediation})

    if not _bool(p, "authenticationEnabled", False) or not p.get("authenticationProviders", "").strip():
        add("PULSAR-001", "CRITICAL", "Broker authentication disabled or providers empty",
            f"authenticationEnabled={p.get('authenticationEnabled','<unset>')}, authenticationProviders={p.get('authenticationProviders','<empty>')!r}.",
            "Set authenticationEnabled=true and configure AuthenticationProviderToken or AuthenticationProviderTls.")

    if not _bool(p, "authorizationEnabled", False):
        add("PULSAR-002", "CRITICAL", "Broker authorization disabled",
            "authorizationEnabled is false or unset; authenticated clients have unrestricted tenant/topic access.",
            "Set authorizationEnabled=true and assign least-privilege namespace permissions.")

    super_roles = {r.strip().lower() for r in p.get("superUserRoles", "").split(",") if r.strip()}
    anon_role = p.get("anonymousUserRole", "").strip().lower()
    if _bool(p, "allowAnonymousUser", False) or (anon_role and anon_role in super_roles) or bool(super_roles & {"anonymous", "*", "public"}):
        add("PULSAR-003", "HIGH", "Anonymous user access or overly broad superUserRoles",
            f"allowAnonymousUser={p.get('allowAnonymousUser')}, anonymousUserRole={anon_role!r}, superUserRoles={sorted(super_roles)}.",
            "Disable anonymous access and restrict superUserRoles to dedicated admin/broker service identities.")

    tls_on = _bool(p, "tlsEnabled", False)
    if not tls_on or not p.get("brokerServicePortTls") or not p.get("webServicePortTls"):
        add("PULSAR-004", "HIGH", "Broker/Admin TLS disabled or TLS ports unconfigured",
            f"tlsEnabled={tls_on}, brokerServicePortTls={p.get('brokerServicePortTls')!r}, webServicePortTls={p.get('webServicePortTls')!r}.",
            "Enable tlsEnabled=true, configure brokerServicePortTls=6651 & webServicePortTls=8443, and disable plaintext ports.")

    protos = [x.strip() for x in p.get("tlsProtocols", "TLSv1.3,TLSv1.2").split(",") if x.strip()]
    if _bool(p, "tlsAllowInsecureConnection", False) or any(pr.lower() in {"tlsv1", "tlsv1.1", "sslv3"} for pr in protos):
        add("PULSAR-005", "HIGH", "Insecure TLS connection or weak protocol allowed",
            f"tlsAllowInsecureConnection={p.get('tlsAllowInsecureConnection')}, tlsProtocols={protos}.",
            "Set tlsAllowInsecureConnection=false and restrict tlsProtocols=TLSv1.3,TLSv1.2.")

    if not _bool(p, "brokerClientTlsEnabled", False) or not _bool(p, "bookkeeperTLSClientAuthentication", False):
        add("PULSAR-006", "HIGH", "Internal broker-to-broker or BookKeeper TLS unhardened",
            f"brokerClientTlsEnabled={p.get('brokerClientTlsEnabled','false')}, bookkeeperTLSClientAuthentication={p.get('bookkeeperTLSClientAuthentication','false')}.",
            "Enable brokerClientTlsEnabled=true and bookkeeperTLSClientAuthentication=true for east-west encryption.")

    tok_key = p.get("tokenSecretKey", "").strip()
    if tok_key and not tok_key.startswith("file://"):
        add("PULSAR-007", "CRITICAL", "Inline tokenSecretKey embedded in broker.conf",
            "tokenSecretKey uses inline data/plaintext instead of a protected file:// URI.",
            "Move the signing key to a 0400-permission secret file referenced via file:///etc/pulsar/secrets/jwt.key.")

    if _bool(p, "allowAutoTopicCreation", True):
        add("PULSAR-008", "MEDIUM", "Unrestricted automatic topic creation enabled",
            "allowAutoTopicCreation is true (default), enabling topic-explosion DoS by misbehaving clients.",
            "Set allowAutoTopicCreation=false in production and pre-provision topics via pulsar-admin.")

    weights = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}

def _self_test() -> None:
    # Regression test for even trailing backslashes and whitespace separator
    edge_props = parse_properties("foo=bar\\\\\nauthenticationEnabled true\n")
    assert edge_props["foo"] == "bar\\\\" and edge_props["authenticationEnabled"] == "true"

    bad_conf = """
# Insecure Pulsar broker.conf
authenticationEnabled=false
authorizationEnabled=false
allowAnonymousUser=true
anonymousUserRole=anonymous
superUserRoles=admin,anonymous
tlsEnabled=false
tlsAllowInsecureConnection=false
tlsProtocols=tlsv1.1,TLSv1.2
brokerClientTlsEnabled=false
bookkeeperTLSClientAuthentication=false
tokenSecretKey=data:;base64,c2VjcmV0a2V5MTIzNDU2Nzg5MA==
allowAutoTopicCreation=true
"""
    r_bad = audit_pulsar(bad_conf)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {f"PULSAR-00{i}" for i in range(1, 9)}
    assert expected == ids, f"Mismatch: {expected ^ ids}"
    assert r_bad["score"] == 0

    good_conf = """
authenticationEnabled true
authenticationProviders=org.apache.pulsar.broker.authentication.AuthenticationProviderToken
authorizationEnabled=true
allowAnonymousUser=false
superUserRoles=pulsar-admin,broker-svc
tlsEnabled=true
brokerServicePortTls=6651
webServicePortTls=8443
tlsAllowInsecureConnection=false
tlsProtocols=TLSv1.3,TLSv1.2
brokerClientTlsEnabled=true
bookkeeperTLSClientAuthentication=true
tokenSecretKey=file:///etc/pulsar/secrets/token.key
allowAutoTopicCreation=false
"""
    r_good = audit_pulsar(good_conf)
    assert r_good["findings_count"] == 0 and r_good["score"] == 100, f"Unexpected: {r_good}"
    print(f"P07 PULSAR AUDITOR SELF-TEST PASS (insecure={len(ids)} rules, secure_score={r_good['score']})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Apache Pulsar broker.conf Security Auditor")
    ap.add_argument("--conf", help="Path to broker.conf")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.conf:
        _self_test()
    else:
        print(json.dumps(audit_pulsar(Path(args.conf).read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
