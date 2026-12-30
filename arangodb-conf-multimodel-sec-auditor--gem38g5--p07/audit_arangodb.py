#!/usr/bin/env python3
"""ArangoDB arangod.conf static security auditor (V3 hardened)."""
import argparse, json, re
from pathlib import Path

ENV_REF_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")

def strip_comment(val: str) -> str:
    q, out, i = None, [], 0
    while i < len(val):
        ch = val[i]
        if q:
            out.append(ch)
            if ch == "\\" and i + 1 < len(val):
                out.append(val[i + 1]); i += 2; continue
            if ch == q: q = None
        else:
            if ch in ("'", '"'): q = ch; out.append(ch)
            elif ch in ("#", ";") and (i == 0 or val[i - 1].isspace()): break
            else: out.append(ch)
        i += 1
    return "".join(out).strip()

def unq(v: str) -> str:
    v = v.strip()
    return v[1:-1] if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"') else v

def parse_ini(text: str):
    sec, cfg = "default", {}
    for idx, raw in enumerate(text.splitlines(), 1):
        line = strip_comment(raw.strip())
        if not line or line.startswith(("#", ";")): continue
        if line.startswith("[") and line.endswith("]"):
            sec = line[1:-1].strip().lower(); continue
        if "=" in line:
            k, v = line.split("=", 1)
            cfg.setdefault(sec, {}).setdefault(k.strip().lower(), []).append((unq(v), idx))
    return cfg

def audit_arangodb(text: str):
    cfg = parse_ini(text)
    findings = []
    def add(r, s, m, ln=0): findings.append({"rule": r, "severity": s, "message": m, "line": ln})
    def last(sec, k, d=""):
        vals = cfg.get(sec, {}).get(k)
        return vals[-1] if vals else (d, 0)

    auth, ln = last("server", "authentication", "false")
    if auth.lower() != "true":
        add("AR-AUTH-01", "CRITICAL", "server.authentication is not true", ln)

    ep, ln = last("server", "endpoint", "tcp://127.0.0.1:8529")
    epl = ep.lower()
    if not (epl.startswith("ssl://") or epl.startswith("https://") or epl.startswith("unix://")):
        add("AR-TLS-01", "CRITICAL", f"server.endpoint uses unencrypted scheme ({ep}); use ssl://", ln)
    if "0.0.0.0" in ep or "[::]" in ep:
        add("AR-NET-01", "HIGH", f"server.endpoint binds wildcard interface ({ep})", ln)

    proto, ln = last("ssl", "protocol", "4")
    try: pval = int(proto)
    except ValueError: pval = 0
    if pval < 5:
        add("AR-TLS-02", "HIGH", f"ssl.protocol={proto} allows legacy TLS (<5 / TLSv1.2)", ln)

    js_exec, ln = last("javascript", "allow-admin-execute", "false")
    if js_exec.lower() == "true":
        add("AR-JS-01", "CRITICAL", "javascript.allow-admin-execute is true (remote code execution surface)", ln)

    for val, ln in cfg.get("server", {}).get("jwt-secret", []):
        if val and not ENV_REF_RE.match(val):
            add("AR-SEC-01", "CRITICAL", "server.jwt-secret is hardcoded; use jwt-secret-keyfile or ${ENV_VAR}", ln)

    aud, ln = last("audit", "output", "")
    if not aud:
        add("AR-LOG-01", "MEDIUM", "audit.output is not configured", ln)

    return findings

def self_test():
    insecure = """
[server] # prod section with inline comment
authentication = false
endpoint = http://0.0.0.0:8529
jwt-secret = plain_jwt_secret
[ssl]
protocol = 4
[javascript]
allow-admin-execute = true
"""
    hardened = """
[server] # hardened
authentication = true
endpoint = ssl://10.0.2.10:8529
jwt-secret = ${ARANGO_JWT_SECRET}
[ssl]
protocol = 9
[javascript]
allow-admin-execute = false
[audit]
output = file:///var/log/arangodb3/audit.log
"""
    f_in = audit_arangodb(insecure)
    f_ok = audit_arangodb(hardened)
    assert len(f_in) == 7, f"Expected 7, got {len(f_in)}: {f_in}"
    assert len(f_ok) == 0, f"Expected 0, got {len(f_ok)}: {f_ok}"
    print(f"[PASS] ArangoDB auditor V3 self-test passed (insecure={len(f_in)}, hardened={len(f_ok)})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: self_test()
    elif args.file: print(json.dumps(audit_arangodb(Path(args.file).read_text(encoding="utf-8")), indent=2))
    else: ap.print_help()
