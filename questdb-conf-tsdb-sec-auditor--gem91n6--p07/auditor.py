#!/usr/bin/env python3
"""QuestDB server.conf Offline Security Configuration Auditor (Zero-Dependency CLI)."""
import argparse, json, re

LOOPBACK_PREFIXES = ("127.0.0.1:", "localhost:", "[::1]:")

def parse_props(text: str):
    props = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        m = re.split(r"(?<!\\)[=:]", line, maxsplit=1)
        if len(m) == 2:
            k, v = m[0].strip(), m[1].strip()
            if len(v) >= 2 and v[0] in ('"', "'"):
                q = v[0]
                end = v.find(q, 1)
                v = v[1:end] if end != -1 else v[1:]
            else:
                v = re.split(r"\s+[#!]", v, maxsplit=1)[0].strip()
            props[k] = v
    return props

def is_loopback_bind(val: str) -> bool:
    v = val.strip().lower()
    return v.startswith(LOOPBACK_PREFIXES) or v in ("127.0.0.1", "localhost", "::1")

def audit_questdb(text: str):
    p = parse_props(text)
    findings = []
    def add(rid, sev, key, msg, fix):
        findings.append({"id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    # 1. HTTP Console / REST API bind
    if p.get("http.enabled", "true").lower() == "true":
        hb = p.get("http.net.bind.to", "0.0.0.0:9000")
        if not is_loopback_bind(hb):
            add("QDB-001", "CRITICAL", "http.net.bind.to", f"HTTP Web Console/REST API exposed on non-loopback ({hb}).",
                "Bind http.net.bind.to=127.0.0.1:9000 behind an authenticated TLS reverse proxy or enable Enterprise auth.")
        if p.get("http.security.readonly", "false").lower() != "true" and not p.get("http.user"):
            add("QDB-002", "HIGH", "http.security.readonly", "HTTP REST API allows unauthenticated write SQL queries.",
                "Set http.security.readonly=true or configure http.user/http.password with TLS.")

    # 2. PostgreSQL Wire Protocol
    if p.get("pg.enabled", "true").lower() == "true":
        pgb = p.get("pg.net.bind.to", "0.0.0.0:8812")
        if not is_loopback_bind(pgb):
            add("QDB-003", "HIGH", "pg.net.bind.to", f"PostgreSQL wire interface exposed on non-loopback ({pgb}).",
                "Restrict pg.net.bind.to=127.0.0.1:8812 or isolate via VPC/firewall.")
        pg_user = p.get("pg.user", "admin")
        pg_pwd = p.get("pg.password", "quest")
        if (pg_user == "admin" and pg_pwd == "quest") or len(pg_pwd) < 12:
            add("QDB-004", "CRITICAL", "pg.user/pg.password", "Default or weak PG wire credentials (admin/quest).",
                "Change pg.user and set a strong >=12-char pg.password.")

    # 3. ILP (InfluxDB Line Protocol) TCP Ingestion
    if p.get("line.tcp.enabled", "true").lower() == "true":
        lb = p.get("line.tcp.net.bind.to", "0.0.0.0:9009")
        if not is_loopback_bind(lb):
            add("QDB-005", "HIGH", "line.tcp.net.bind.to", f"ILP TCP ingestion exposed on non-loopback ({lb}).",
                "Bind line.tcp.net.bind.to=127.0.0.1:9009 or require ECDSA auth.")
        if not p.get("line.tcp.auth.db.path"):
            add("QDB-006", "HIGH", "line.tcp.auth.db.path", "ILP TCP ingestion has no JWK/ECDSA authentication file configured.",
                "Configure line.tcp.auth.db.path pointing to a chmod 600 auth.txt key file.")

    # 4. ILP UDP (unauthenticated by design)
    if p.get("line.udp.enabled", "false").lower() == "true":
        add("QDB-007", "HIGH", "line.udp.enabled", "Unauthenticated ILP UDP listener is enabled (spoofing/injection risk).",
            "Disable line.udp.enabled=false and use authenticated ILP over HTTP/TCP.")

    # 5. COPY root path traversal / broad FS access
    copy_root = (p.get("cairo.sql.copy.root", "").strip().rstrip("/") or "/") if p.get("cairo.sql.copy.root", "").strip() else ""
    if copy_root in ("/", "/etc", "/var", "/home", "C:\\"):
        add("QDB-008", "CRITICAL", "cairo.sql.copy.root", f"Dangerous SQL COPY root directory ({copy_root}).",
            "Restrict cairo.sql.copy.root to a dedicated sandboxed import directory.")

    # 6. Telemetry
    if p.get("telemetry.enabled", "true").lower() == "true":
        add("QDB-009", "LOW", "telemetry.enabled", "Outbound QuestDB telemetry is enabled.",
            "Set telemetry.enabled=false in air-gapped or privacy-sensitive environments.")

    sev_w = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(sev_w.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}

VULN_CONF = """
http.enabled=true
http.net.bind.to=0.0.0.0:9000
http.security.readonly=false
pg.enabled=true
pg.net.bind.to=0.0.0.0:8812
pg.user=admin
pg.password=quest
line.tcp.enabled=true
line.tcp.net.bind.to=0.0.0.0:9009
line.udp.enabled=true
cairo.sql.copy.root=/
telemetry.enabled=true
"""

HARDENED_CONF = """
http.enabled=true
http.net.bind.to=127.0.0.1:9000
http.security.readonly=true
pg.enabled=true
pg.net.bind.to=127.0.0.1:8812
pg.user=tsdb_ops
pg.password=Sup3r!Str0ng#QDB2027
line.tcp.enabled=true
line.tcp.net.bind.to=127.0.0.1:9009
line.tcp.auth.db.path=/etc/questdb/ilp-auth.txt
line.udp.enabled=false
cairo.sql.copy.root=/var/lib/questdb/imports
telemetry.enabled=false
"""

def self_test():
    rv = audit_questdb(VULN_CONF)
    ids = {f["id"] for f in rv["findings"]}
    expected = {f"QDB-00{i}" for i in range(1, 10)}
    assert expected == ids, f"Diff: {expected ^ ids}"
    rh = audit_questdb(HARDENED_CONF)
    assert rh["findings_count"] == 0 and rh["score"] == 100, f"Unexpected hardened findings: {rh}"
    print(f"P07 QuestDB SELF-TEST PASS: vuln_findings={rv['findings_count']} (score={rv['score']}), hardened_score={rh['score']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="QuestDB server.conf Security Auditor")
    ap.add_argument("--file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        self_test()
    else:
        res = audit_questdb(open(args.file, encoding="utf-8").read())
        print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else f"Score: {res['score']}/100 ({res['findings_count']} findings)")
