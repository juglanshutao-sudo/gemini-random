#!/usr/bin/env python3
"""Static security auditor for Neo4j neo4j.conf configuration."""
import json, sys
from pathlib import Path

def strip_comment(line: str) -> str:
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            out.append(ch)
            if ch == quote and (i == 0 or line[i - 1] != "\\"):
                quote = None
        else:
            if ch in ("'", '"'):
                quote = ch; out.append(ch)
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                break
            else:
                out.append(ch)
    return "".join(out).strip()

def parse_conf(text: str) -> dict:
    cfg = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        clean = strip_comment(line)
        if "=" in clean:
            k, v = clean.split("=", 1)
            cfg[k.strip()] = v.strip().strip('"').strip("'")
    return cfg

def audit(text: str) -> list:
    c = parse_conf(text)
    findings = []
    def add(rule, sev, msg):
        findings.append({"rule": rule, "severity": sev, "message": msg})

    if c.get("dbms.security.auth_enabled", "true").lower() != "true":
        add("N4J-AUTH-01", "CRITICAL", "dbms.security.auth_enabled is disabled")
    for lk in ("server.default_listen_address", "server.bolt.listen_address", "server.http.listen_address", "server.https.listen_address"):
        lv = c.get(lk, "")
        if lv.startswith("0.0.0.0") or lv.startswith("::") or lv.startswith("[::]"):
            add("N4J-NET-01", "HIGH", f"{lk}={lv} binds all network interfaces")
    if c.get("server.bolt.tls_level", "DISABLED").upper() != "REQUIRED":
        add("N4J-TLS-01", "HIGH", "server.bolt.tls_level should be REQUIRED for encrypted Bolt traffic")
    if c.get("server.https.enabled", "false").lower() != "true":
        add("N4J-TLS-02", "MEDIUM", "server.https.enabled is not true")
    if c.get("server.http.enabled", "true").lower() == "true":
        add("N4J-TLS-03", "MEDIUM", "Unencrypted server.http.enabled is true")
    procs = c.get("dbms.security.procedures.unrestricted", "")
    if "*" in procs:
        add("N4J-PROC-01", "CRITICAL", "Wildcard '*' in dbms.security.procedures.unrestricted")
    if c.get("dbms.security.allow_csv_import_from_file_urls", "false").lower() == "true":
        add("N4J-FS-01", "HIGH", "dbms.security.allow_csv_import_from_file_urls permits local file reads")
    import re as _re
    imp_dir = _re.sub(r"/+", "/", c.get("server.directories.import", ""))
    if imp_dir == "/":
        add("N4J-FS-02", "CRITICAL", "server.directories.import points to filesystem root '/'")
    if c.get("dbms.security.logs.query.enabled", "OFF").upper() == "OFF":
        add("N4J-LOG-01", "LOW", "Query audit logging is disabled")
    return findings

INSECURE = """
dbms.security.auth_enabled=false
server.default_listen_address=0.0.0.0
server.bolt.tls_level=DISABLED
server.http.enabled=true
server.https.enabled=false
dbms.security.procedures.unrestricted=apoc.*,algo.*,*
dbms.security.allow_csv_import_from_file_urls=true
server.directories.import=/
"""

HARDENED = """
dbms.security.auth_enabled=true
server.default_listen_address=127.0.0.1
server.bolt.tls_level=REQUIRED
server.http.enabled=false
server.https.enabled=true
dbms.security.procedures.unrestricted=apoc.meta.stats
dbms.security.allow_csv_import_from_file_urls=false
server.directories.import=/var/lib/neo4j/import
dbms.security.logs.query.enabled=INFO
"""

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        fb, fg = audit(INSECURE), audit(HARDENED)
        assert len(fb) >= 7, f"Expected >=7 findings, got {fb}"
        assert len(fg) == 0, f"Expected 0 findings, got {fg}"
        print(f"[PASS] neo4j.conf auditor self-test: insecure={len(fb)}, hardened={len(fg)}")
        sys.exit(0)
    if len(sys.argv) < 2:
        print("Usage: audit_neo4j.py <neo4j.conf> | --self-test")
        sys.exit(2)
    print(json.dumps(audit(Path(sys.argv[1]).read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
