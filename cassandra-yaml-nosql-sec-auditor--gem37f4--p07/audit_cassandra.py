#!/usr/bin/env python3
"""Apache Cassandra cassandra.yaml security auditor (V3 hardened)."""
import argparse, json
from pathlib import Path

VALID_AUTHN = {"PasswordAuthenticator", "org.apache.cassandra.auth.PasswordAuthenticator"}
VALID_AUTHZ = {"CassandraAuthorizer", "org.apache.cassandra.auth.CassandraAuthorizer"}

def strip_inline_comment(val: str) -> str:
    in_quote = None
    out = []
    for i, ch in enumerate(val):
        if in_quote:
            out.append(ch)
            if ch == in_quote and (i == 0 or val[i - 1] != "\\"):
                in_quote = None
        else:
            if ch in ("'", '"'):
                in_quote = ch
                out.append(ch)
            elif ch == "#" and (i == 0 or val[i - 1].isspace()):
                break
            else:
                out.append(ch)
    return "".join(out).strip()

def unq(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val

def parse_yaml_flat(text: str):
    stack = []
    data = {}
    for idx, raw in enumerate(text.splitlines(), 1):
        cleaned = strip_inline_comment(raw)
        if not cleaned or cleaned.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = cleaned.strip()
        if ":" not in line or line.startswith("- "):
            continue
        k, v = line.split(":", 1)
        k = k.strip()
        v = unq(v)
        while stack and stack[-1][0] >= indent:
            stack.pop()
        path = ".".join([x[1] for x in stack] + [k])
        if not v:
            stack.append((indent, k))
        else:
            data.setdefault(path, []).append((v, idx))
    return data

def audit_cassandra(text: str):
    data = parse_yaml_flat(text)
    findings = []
    def add(rule, sev, msg, line=0):
        findings.append({"rule": rule, "severity": sev, "message": msg, "line": line})
    def last(key, default=""):
        vals = data.get(key)
        return vals[-1] if vals else (default, 0)

    authn, ln = last("authenticator", "AllowAllAuthenticator")
    if authn not in VALID_AUTHN:
        add("CAS-AUTH-01", "CRITICAL", f"authenticator is '{authn}'; use PasswordAuthenticator", ln)

    authz, ln = last("authorizer", "AllowAllAuthorizer")
    if authz not in VALID_AUTHZ:
        add("CAS-AUTH-02", "CRITICAL", f"authorizer is '{authz}'; use CassandraAuthorizer", ln)

    c_enc, ln = last("client_encryption_options.enabled", "false")
    if c_enc.lower() != "true":
        add("CAS-TLS-01", "CRITICAL", "client_encryption_options.enabled is not true", ln)

    s_enc, ln = last("server_encryption_options.internode_encryption", "none")
    if s_enc.lower() not in ("all", "dc", "rack"):
        add("CAS-TLS-02", "HIGH", f"server_encryption_options.internode_encryption is '{s_enc}'; set to 'all'", ln)

    rpc, ln = last("rpc_address", "localhost")
    if rpc in ("0.0.0.0", "::"):
        add("CAS-NET-01", "HIGH", "rpc_address binds to wildcard 0.0.0.0/::", ln)

    udf, ln = last("enable_user_defined_functions", "false")
    if udf.lower() == "true":
        add("CAS-UDF-01", "MEDIUM", "enable_user_defined_functions is true (code execution risk)", ln)

    audit_en, ln = last("audit_logging_options.enabled", "false")
    if audit_en.lower() != "true":
        add("CAS-LOG-01", "MEDIUM", "audit_logging_options.enabled is not true", ln)

    return findings

def self_test():
    insecure = """
authenticator: AllowAllAuthenticator
authorizer: AllowAllAuthorizer
rpc_address: 0.0.0.0
enable_user_defined_functions: true
client_encryption_options:
  enabled: false
server_encryption_options:
  internode_encryption: none
audit_logging_options:
  enabled: false
"""
    hardened = """
authenticator: org.apache.cassandra.auth.PasswordAuthenticator # FQCN supported
authorizer: org.apache.cassandra.auth.CassandraAuthorizer
rpc_address: 10.0.1.15
enable_user_defined_functions: false
client_encryption_options:
  enabled: true
server_encryption_options:
  internode_encryption: all
audit_logging_options:
  enabled: true
"""
    f_in = audit_cassandra(insecure)
    f_ok = audit_cassandra(hardened)
    assert len(f_in) == 7, f"Expected 7 insecure findings, got {len(f_in)}: {f_in}"
    assert len(f_ok) == 0, f"Expected 0 hardened findings, got {len(f_ok)}: {f_ok}"
    print(f"[PASS] Cassandra auditor self-test passed (insecure={len(f_in)}, hardened={len(f_ok)})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    elif args.file:
        print(json.dumps(audit_cassandra(Path(args.file).read_text(encoding="utf-8")), indent=2))
    else:
        ap.print_help()
