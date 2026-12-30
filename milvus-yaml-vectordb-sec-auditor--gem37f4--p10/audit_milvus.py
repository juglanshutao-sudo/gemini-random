#!/usr/bin/env python3
"""Milvus milvus.yaml vector database security auditor (V3 hardened)."""
import argparse, json, re
from pathlib import Path

ENV_REF_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")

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

def parse_yaml_paths(text: str):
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

def audit_milvus(text: str):
    data = parse_yaml_paths(text)
    findings = []
    def add(rule, sev, msg, line=0):
        findings.append({"rule": rule, "severity": sev, "message": msg, "line": line})
    def last(key, default=""):
        vals = data.get(key)
        return vals[-1] if vals else (default, 0)

    auth, ln = last("common.security.authorizationEnabled", "false")
    if auth.lower() != "true":
        add("MLV-AUTH-01", "CRITICAL", "common.security.authorizationEnabled is not true", ln)

    tls_mode, ln = last("common.security.tlsMode", "0")
    if tls_mode not in ("1", "2"):
        add("MLV-TLS-01", "CRITICAL", f"common.security.tlsMode is '{tls_mode}'; enable TLS (1 or 2)", ln)

    minio_ssl, ln = last("minio.useSSL", "false")
    if minio_ssl.lower() != "true":
        add("MLV-TLS-02", "HIGH", "minio.useSSL is not true", ln)

    etcd_ssl, ln = last("etcd.ssl.enabled", "false")
    if etcd_ssl.lower() != "true":
        add("MLV-TLS-03", "HIGH", "etcd.ssl.enabled is not true", ln)

    # Check ALL occurrences of secret keys to prevent duplicate-key shadowing
    secret_keys = [
        "common.security.defaultRootPassword",
        "minio.secretAccessKey",
        "minio.accessKeyID",
        "etcd.auth.password",
    ]
    for sk in secret_keys:
        for val, sln in data.get(sk, []):
            if val and not ENV_REF_RE.match(val):
                add("MLV-SEC-01", "CRITICAL", f"{sk} contains hardcoded secret; use ${{ENV_VAR}}", sln)

    return findings

def self_test():
    insecure = """
common:
  security:
    authorizationEnabled: false
    tlsMode: 0
    defaultRootPassword: MilvusDefaultPassword
minio:
  useSSL: false
  accessKeyID: minioadmin
  secretAccessKey: minioadmin
etcd:
  ssl:
    enabled: false
"""
    hardened = """
common:
  security:
    authorizationEnabled: true # required
    tlsMode: 2
    defaultRootPassword: ${milvus_root_pw}
minio:
  useSSL: true
  accessKeyID: ${MINIO_ACCESS_KEY}
  secretAccessKey: ${MINIO_SECRET_KEY}
etcd:
  ssl:
    enabled: true
"""
    f_in = audit_milvus(insecure)
    f_ok = audit_milvus(hardened)
    assert len(f_in) == 7, f"Expected 7 insecure findings, got {len(f_in)}: {f_in}"
    assert len(f_ok) == 0, f"Expected 0 hardened findings, got {len(f_ok)}: {f_ok}"
    print(f"[PASS] Milvus auditor self-test passed (insecure={len(f_in)}, hardened={len(f_ok)})")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    elif args.file:
        print(json.dumps(audit_milvus(Path(args.file).read_text(encoding="utf-8")), indent=2))
    else:
        ap.print_help()
