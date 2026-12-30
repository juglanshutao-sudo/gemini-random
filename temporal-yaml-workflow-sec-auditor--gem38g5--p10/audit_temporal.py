#!/usr/bin/env python3
"""Temporal Server config.yaml static security auditor."""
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
            elif ch == "#" and (i == 0 or val[i - 1].isspace()): break
            else: out.append(ch)
        i += 1
    return "".join(out).strip()

def unq(v: str) -> str:
    v = v.strip()
    return v[1:-1] if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"') else v

def parse_yaml(text: str):
    stack, data = [], {}
    for idx, raw in enumerate(text.splitlines(), 1):
        cleaned = strip_comment(raw)
        if not cleaned or cleaned.startswith("#"): continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = cleaned.strip()
        if ":" not in line or line.startswith("- "): continue
        k, v = line.split(":", 1)
        k, v = unq(k), unq(v)
        while stack and stack[-1][0] >= indent: stack.pop()
        path = ".".join([x[1] for x in stack] + [k])
        if not v: stack.append((indent, k))
        else: data.setdefault(path, []).append((v, idx))
    return data

def audit_temporal(text: str):
    data = parse_yaml(text)
    findings = []
    def add(r, s, m, ln=0): findings.append({"rule": r, "severity": s, "message": m, "line": ln})
    def last(k, d=""): return data[k][-1] if k in data else (d, 0)

    # TMP-TLS-01: internode TLS certFile configured
    icert, ln = last("global.tls.internode.server.certFile", "")
    if not icert:
        add("TMP-TLS-01", "CRITICAL", "global.tls.internode.server.certFile is not configured (plaintext internode RPC)", ln)

    # TMP-TLS-02: internode mTLS requireClientAuth
    iauth, ln = last("global.tls.internode.server.requireClientAuth", "false")
    if iauth.lower() != "true":
        add("TMP-TLS-02", "HIGH", "global.tls.internode.server.requireClientAuth is not true (mTLS disabled)", ln)

    # TMP-TLS-03: frontend TLS certFile configured
    fcert, ln = last("global.tls.frontend.server.certFile", "")
    if not fcert:
        add("TMP-TLS-03", "CRITICAL", "global.tls.frontend.server.certFile is not configured (plaintext gRPC frontend)", ln)

    # TMP-AUTH-01: authorizer configured (default is noopAuthorizer)
    authz, ln = last("global.authorization.authorizer", "noopAuthorizer")
    if not authz or authz.lower() == "noopauthorizer":
        add("TMP-AUTH-01", "CRITICAL", "global.authorization.authorizer is noop/unset (no RBAC enforcement)", ln)

    # TMP-AUTH-02: jwtKeyProvider or claimMapper configured
    cm, ln = last("global.authorization.claimMapper", "")
    if not cm or cm.lower() == "noopclaimmapper":
        add("TMP-AUTH-02", "HIGH", "global.authorization.claimMapper is unset/noop", ln)

    # TMP-NET-01: rpc.bindOnIP wildcard
    for k, vals in data.items():
        if k.endswith(".rpc.bindOnIP"):
            val, ln = vals[-1]
            if val in ("0.0.0.0", "::", "[::]") or val.startswith(("0.0.0.0:", "[::]:")):
                add("TMP-NET-01", "MEDIUM", f"{k} binds wildcard interface {val}", ln)

    # TMP-SEC-01: hardcoded persistence/visibility passwords (all occurrences)
    for k, vals in data.items():
        if k.endswith(".password") or k.endswith(".secret"):
            for val, ln in vals:
                if val and not ENV_REF_RE.match(val):
                    add("TMP-SEC-01", "CRITICAL", f"{k} contains hardcoded secret; use ${{ENV_VAR}}", ln)

    return findings

def self_test():
    insecure = """
global:
  tls:
    internode:
      server:
        requireClientAuth: false
  authorization:
    authorizer: noopAuthorizer
services:
  frontend:
    rpc:
      bindOnIP: 0.0.0.0
persistence:
  datastores:
    default:
      sql:
        password: plain_db_password
"""
    hardened = """
global:
  tls:
    internode:
      server:
        certFile: /etc/temporal/certs/internode.pem # mTLS
        requireClientAuth: true
    frontend:
      server:
        certFile: /etc/temporal/certs/frontend.pem
  authorization:
    authorizer: default
    claimMapper: default
services:
  frontend:
    rpc:
      bindOnIP: 10.0.5.12
persistence:
  datastores:
    default:
      sql:
        password: ${TEMPORAL_DB_PASSWORD}
"""
    f_in = audit_temporal(insecure)
    f_ok = audit_temporal(hardened)
    assert len(f_in) == 7, f"Expected 7, got {len(f_in)}: {f_in}"
    assert len(f_ok) == 0, f"Expected 0, got {len(f_ok)}: {f_ok}"
    print(f"[PASS] Temporal auditor self-test passed (insecure={len(f_in)}, hardened={len(f_ok)})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: self_test()
    elif args.file: print(json.dumps(audit_temporal(Path(args.file).read_text(encoding="utf-8")), indent=2))
    else: ap.print_help()
