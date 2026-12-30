#!/usr/bin/env python3
"""Static security auditor for SonarQube sonar.properties configuration."""
import json, re, sys
from pathlib import Path

ENV_REF_RE = re.compile(r"^\$\{[A-Z0-9_]+\}$")

def strip_inline_comment(line: str) -> str:
    out, quote = [], None
    for i, ch in enumerate(line):
        if quote:
            out.append(ch)
            if ch == quote and (i == 0 or line[i - 1] != "\\"):
                quote = None
        else:
            if ch in ("'", '"'):
                quote = ch
                out.append(ch)
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                break
            else:
                out.append(ch)
    return "".join(out).strip()

def parse_props(text: str) -> dict:
    props = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("!"):
            continue
        clean = strip_inline_comment(line)
        if "=" not in clean:
            continue
        k, v = clean.split("=", 1)
        props[k.strip()] = v.strip().strip('"').strip("'")
    return props

def audit(text: str) -> list:
    p = parse_props(text)
    findings = []
    def add(rule, sev, msg):
        findings.append({"rule": rule, "severity": sev, "message": msg})

    host = p.get("sonar.web.host", "0.0.0.0")
    if host in ("0.0.0.0", "::"):
        add("SQ-NET-01", "MEDIUM", f"sonar.web.host={host} binds all interfaces without explicit reverse-proxy isolation")
    force_auth = p.get("sonar.forceAuthentication", "").lower()
    if force_auth != "true":
        add("SQ-AUTH-01", "HIGH", "sonar.forceAuthentication is not explicitly set to true")
    for key in ("sonar.jdbc.password", "sonar.auth.jwtBase64Hs256Secret", "sonar.secretKeyPath"):
        val = p.get(key, "")
        if key == "sonar.secretKeyPath":
            if not val:
                add("SQ-SEC-01", "MEDIUM", "sonar.secretKeyPath not configured for encrypted settings")
        elif val and not ENV_REF_RE.match(val):
            add("SQ-SEC-02", "CRITICAL", f"{key} contains a hardcoded literal instead of strict ${{ENV_VAR}} reference")
    if p.get("sonar.log.level", "").upper() in ("DEBUG", "TRACE"):
        add("SQ-LOG-01", "LOW", "sonar.log.level is DEBUG/TRACE in production config")
    if p.get("sonar.web.javaAdditionalOpts", "") and "-Dcom.sun.management.jmxremote" in p["sonar.web.javaAdditionalOpts"]:
        if "ssl=false" in p["sonar.web.javaAdditionalOpts"] or "authenticate=false" in p["sonar.web.javaAdditionalOpts"]:
            add("SQ-JMX-01", "CRITICAL", "Insecure JMX remote flag detected in sonar.web.javaAdditionalOpts")
    if p.get("sonar.search.host", "127.0.0.1") not in ("127.0.0.1", "localhost", "::1"):
        add("SQ-NET-02", "HIGH", "sonar.search.host exposes embedded Elasticsearch beyond loopback")
    jdbc_url = p.get("sonar.jdbc.url", "").lower()
    if not jdbc_url.startswith("jdbc:postgresql://"):
        add("SQ-DB-01", "MEDIUM", "sonar.jdbc.url is missing or not using production PostgreSQL")
    elif not re.search(r"sslmode=(require|verify-ca|verify-full)\b", jdbc_url):
        add("SQ-DB-01", "HIGH", "sonar.jdbc.url PostgreSQL connection lacks sslmode=require|verify-ca|verify-full")
    return findings

INSECURE = """
sonar.web.host=0.0.0.0
sonar.forceAuthentication=false
sonar.jdbc.password=admin123
sonar.auth.jwtBase64Hs256Secret=hardcoded-secret-xyz
sonar.search.host=0.0.0.0
sonar.jdbc.url=jdbc:h2:tcp://localhost/sonar
sonar.log.level=DEBUG
"""

HARDENED = """
sonar.web.host=127.0.0.1
sonar.forceAuthentication=true
sonar.jdbc.password=${SONAR_JDBC_PASSWORD}
sonar.auth.jwtBase64Hs256Secret=${SONAR_JWT_SECRET}
sonar.secretKeyPath=/etc/sonarqube/sonar-secret.txt
sonar.search.host=127.0.0.1
sonar.jdbc.url=jdbc:postgresql://db.internal:5432/sonar?sslmode=verify-full
sonar.log.level=INFO
"""

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        f_bad = audit(INSECURE)
        f_good = audit(HARDENED)
        assert len(f_bad) >= 5, f"Expected >=5 findings on insecure, got {f_bad}"
        assert len(f_good) == 0, f"Expected 0 findings on hardened, got {f_good}"
        print(f"[PASS] sonar.properties auditor self-test: insecure={len(f_bad)}, hardened={len(f_good)}")
        sys.exit(0)
    if len(sys.argv) < 2:
        print("Usage: audit_sonar.py <sonar.properties> | --self-test")
        sys.exit(2)
    print(json.dumps(audit(Path(sys.argv[1]).read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
