"""Apache Kafka server.properties Security & ACL Auditor (V2 hardened Java .properties parser)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def parse_properties(text: str) -> dict[str, str]:
    """Parse Java .properties supporting '=' or ':' delimiters, backslash continuations, and escapes."""
    raw_lines = text.splitlines()
    logical_lines: list[str] = []
    buf = ""
    for line in raw_lines:
        stripped = line.lstrip()
        if not buf and (not stripped or stripped.startswith("#") or stripped.startswith("!")):
            continue
        # Count trailing backslashes for line continuation
        bs = 0
        i = len(line) - 1
        while i >= 0 and line[i] == "\\":
            bs += 1
            i -= 1
        if bs % 2 == 1:
            buf += line[:-1]
        else:
            buf += line
            logical_lines.append(buf)
            buf = ""
    if buf:
        logical_lines.append(buf)

    props: dict[str, str] = {}
    for line in logical_lines:
        line = line.lstrip()
        if not line or line[0] in ("#", "!"):
            continue
        # Find first unescaped '=', ':', or whitespace delimiter
        key_chars: list[str] = []
        i = 0
        n = len(line)
        while i < n:
            ch = line[i]
            if ch == "\\" and i + 1 < n:
                key_chars.append(line[i + 1])
                i += 2
                continue
            if ch in ("=", ":", " ", "\t"):
                break
            key_chars.append(ch)
            i += 1
        key = "".join(key_chars).strip()
        # Skip whitespace and at most one '=' or ':'
        while i < n and line[i] in (" ", "\t"):
            i += 1
        if i < n and line[i] in ("=", ":"):
            i += 1
        while i < n and line[i] in (" ", "\t"):
            i += 1
        val = line[i:].strip()
        # Unescape standard Java .properties escapes in value
        val = re.sub(r"\\([=:\\])", r"\1", val)
        if key:
            props[key] = val
    return props


def _parse_protocol_map(raw: str) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for part in raw.split(","):
        if ":" in part:
            name, proto = part.split(":", 1)
            mapping[name.strip().upper()] = proto.strip().upper()
    return mapping


def _extract_schemes(listeners_str: str) -> list[str]:
    schemes = []
    for entry in listeners_str.split(","):
        entry = entry.strip()
        if "://" in entry:
            schemes.append(entry.split("://", 1)[0].strip().upper())
    return schemes


def audit_kafka_properties(text: str) -> list[dict]:
    p = parse_properties(text)
    findings: list[dict] = []

    def add(rule: str, sev: str, msg: str, key: str = "") -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg})

    proto_map = _parse_protocol_map(p.get("listener.security.protocol.map", ""))
    has_tls = False

    def check_listener_prop(prop_name: str, rule_id: str) -> None:
        nonlocal has_tls
        raw = p.get(prop_name, "")
        for name in _extract_schemes(raw):
            resolved = proto_map.get(name, name)
            if resolved in ("PLAINTEXT", "SASL_PLAINTEXT"):
                add(rule_id, "CRITICAL", f"{prop_name} exposes unencrypted listener '{name}' (protocol {resolved})", prop_name)
            elif resolved in ("SSL", "SASL_SSL"):
                has_tls = True

    check_listener_prop("listeners", "KFK001")
    check_listener_prop("advertised.listeners", "KFK001")

    # Inter-broker protocol
    ib_proto = p.get("security.inter.broker.protocol", "").strip().upper()
    ib_name = p.get("inter.broker.listener.name", "").strip().upper()
    resolved_ib = proto_map.get(ib_name, ib_name) if ib_name else ib_proto
    if resolved_ib in ("PLAINTEXT", "SASL_PLAINTEXT"):
        add("KFK009", "CRITICAL", f"Unencrypted inter-broker replication protocol ({resolved_ib})", "inter.broker.listener.name")
    elif resolved_ib in ("SSL", "SASL_SSL"):
        has_tls = True

    # KFK002: Missing authorizer
    if not p.get("authorizer.class.name", "").strip():
        add("KFK002", "HIGH", "No authorizer.class.name configured; ACL enforcement is disabled", "authorizer.class.name")

    # KFK003: allow.everyone.if.no.acl.found
    ae = p.get("allow.everyone.if.no.acl.found", "false").strip().lower()
    if ae == "true" or ae.startswith("true "):
        add("KFK003", "CRITICAL", "allow.everyone.if.no.acl.found=true grants unrestricted access when ACLs are absent", "allow.everyone.if.no.acl.found")

    # KFK004: SSL client auth
    if has_tls and p.get("ssl.client.auth", "none").strip().lower() != "required":
        add("KFK004", "HIGH", "TLS enabled without ssl.client.auth=required (mTLS not enforced)", "ssl.client.auth")

    # KFK005: Unclean leader election
    if p.get("unclean.leader.election.enable", "false").strip().lower() == "true":
        add("KFK005", "HIGH", "unclean.leader.election.enable=true risks committed message data loss", "unclean.leader.election.enable")

    # KFK006: auto.create.topics.enable
    if p.get("auto.create.topics.enable", "true").strip().lower() == "true":
        add("KFK006", "MEDIUM", "auto.create.topics.enable=true allows arbitrary topic creation", "auto.create.topics.enable")

    # KFK007: min.insync.replicas
    try:
        if int(p.get("min.insync.replicas", "1").strip()) < 2:
            add("KFK007", "MEDIUM", "min.insync.replicas < 2 reduces durability against broker failures", "min.insync.replicas")
    except ValueError:
        add("KFK007", "MEDIUM", "Invalid non-integer min.insync.replicas", "min.insync.replicas")

    # KFK008: SSL hostname verification disabled
    if has_tls and "ssl.endpoint.identification.algorithm" in p and p["ssl.endpoint.identification.algorithm"].strip() == "":
        add("KFK008", "HIGH", "ssl.endpoint.identification.algorithm is empty (disables TLS hostname verification)", "ssl.endpoint.identification.algorithm")

    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Apache Kafka server.properties.")
    ap.add_argument("file", help="Path to server.properties")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    findings = audit_kafka_properties(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['key']}): {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
