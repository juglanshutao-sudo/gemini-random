#!/usr/bin/env python3
"""Static security auditor for SurrealDB .env / environment deployment configs."""
import json
import re
import sys

WEAK_PASSWORDS = {"root", "admin", "password", "surreal", "surrealdb", "123456", "changeme", "secret", "test"}
TRUTHY = {"true", "1", "yes", "on"}

def parse_env(text):
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if v and v[0] in ("'", '"'):
            quote = v[0]
            end_idx = v.find(quote, 1)
            if end_idx != -1:
                v = v[1:end_idx]
            else:
                v = v[1:]
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        env[k] = v
    return env

def audit_surrealdb_env(text):
    env = parse_env(text)
    findings = []
    def add(rule_id, severity, msg, fix):
        findings.append({"id": rule_id, "severity": severity, "message": msg, "remediation": fix})

    auth = env.get("SURREAL_AUTH", "").lower()
    auth_disabled = auth in ("false", "0", "no", "off") or (auth == "" and "SURREAL_USER" not in env)
    if auth_disabled:
        add("SDB-001", "CRITICAL", "Authentication disabled or root credentials not enforced.", "Set SURREAL_AUTH=true and configure a strong SURREAL_USER/SURREAL_PASS.")

    pw = env.get("SURREAL_PASS", "")
    if (not auth_disabled and pw == "") or (pw and (pw.lower() in WEAK_PASSWORDS or len(pw) < 12)):
        add("SDB-002", "CRITICAL", f"Missing or weak SURREAL_PASS detected (len={len(pw)}).", "Use a random password >= 16 characters injected via a secrets manager.")

    if env.get("SURREAL_CAPS_ALLOW_ALL", "").lower() in TRUTHY:
        add("SDB-003", "HIGH", "SURREAL_CAPS_ALLOW_ALL=true grants unrestricted scripting, network, and guest capabilities.", "Disable SURREAL_CAPS_ALLOW_ALL and allowlist only required capabilities.")

    allow_net = env.get("SURREAL_CAPS_ALLOW_NET", "").strip().lower()
    if allow_net in ("*", "true", "all", "0.0.0.0/0", "on"):
        add("SDB-004", "HIGH", f"Unrestricted outbound network access (SURREAL_CAPS_ALLOW_NET={allow_net}) risks SSRF.", "Restrict SURREAL_CAPS_ALLOW_NET to explicit trusted CIDRs or hostnames.")

    bind = env.get("SURREAL_BIND", "").strip()
    has_tls = bool(env.get("SURREAL_WEB_CRT") and env.get("SURREAL_WEB_KEY"))
    is_public_bind = (
        bind in ("0.0.0.0", "::", "[::]")
        or bind.startswith("0.0.0.0:")
        or bind.startswith("[::]:")
        or bind.startswith(":::")
    )
    if is_public_bind and not has_tls:
        add("SDB-005", "HIGH", f"Public bind ({bind}) without TLS certificate/key (SURREAL_WEB_CRT/KEY).", "Bind to 127.0.0.1 behind a TLS-terminating proxy or configure SURREAL_WEB_CRT and SURREAL_WEB_KEY.")

    if env.get("SURREAL_CAPS_ALLOW_FUNCS", "").strip().lower() in ("*", "true", "all", "on") and env.get("SURREAL_CAPS_ALLOW_SCRIPTING", "").lower() in TRUTHY:
        add("SDB-006", "MEDIUM", "Embedded JavaScript scripting enabled alongside wildcard functions.", "Disable SURREAL_CAPS_ALLOW_SCRIPTING unless strictly needed.")

    if env.get("SURREAL_LOG", "").lower() in ("trace", "full"):
        add("SDB-007", "LOW", f"Verbose SURREAL_LOG={env.get('SURREAL_LOG')} may leak query parameters or tokens.", "Use SURREAL_LOG=info or warn in production.")

    score = max(0, 100 - sum({"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "findings": findings, "parsed_keys": sorted(env.keys())}

def run_tests():
    insecure = """
    # Dev surrealdb config
    export SURREAL_AUTH=false
    SURREAL_USER=root
    SURREAL_PASS="root" # default password
    SURREAL_BIND=0.0.0.0:8000
    SURREAL_CAPS_ALLOW_ALL=on
    SURREAL_CAPS_ALLOW_NET=ALL
    SURREAL_CAPS_ALLOW_SCRIPTING=true
    SURREAL_CAPS_ALLOW_FUNCS=ALL
    SURREAL_LOG=trace
    """
    r_bad = audit_surrealdb_env(insecure)
    ids = {f["id"] for f in r_bad["findings"]}
    assert ids == {"SDB-001","SDB-002","SDB-003","SDB-004","SDB-005","SDB-006","SDB-007"}, f"Unexpected: {ids}"
    assert r_bad["score"] == 0
    assert parse_env('SURREAL_PASS="root" # comment')["SURREAL_PASS"] == "root"

    # Empty password with auth enabled + bare 0.0.0.0 bind
    edge = 'SURREAL_AUTH=true\nSURREAL_USER=admin\nSURREAL_PASS=""\nSURREAL_BIND=0.0.0.0\n'
    r_edge = audit_surrealdb_env(edge)
    edge_ids = {f["id"] for f in r_edge["findings"]}
    assert {"SDB-002", "SDB-005"}.issubset(edge_ids), f"Edge failed: {edge_ids}"

    hardened = """
    SURREAL_AUTH=true
    SURREAL_USER=svc_surreal_prod
    SURREAL_PASS="V9#kL2$mQp8!xR4@nW7z" # rotated
    SURREAL_BIND=127.0.0.1:8000
    SURREAL_WEB_CRT=/etc/surreal/tls.crt
    SURREAL_WEB_KEY=/etc/surreal/tls.key
    SURREAL_CAPS_ALLOW_ALL=false
    SURREAL_CAPS_ALLOW_NET=10.20.0.0/16
    SURREAL_LOG=warn
    """
    r_good = audit_surrealdb_env(hardened)
    assert r_good["findings"] == [], f"Expected clean, got {r_good['findings']}"
    assert r_good["score"] == 100
    print(f"PASS SurrealDB auditor: bad_findings={len(r_bad['findings'])}, edge_findings={len(r_edge['findings'])}, good_score={r_good['score']}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "--test":
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            print(json.dumps(audit_surrealdb_env(f.read()), indent=2))
    else:
        run_tests()
