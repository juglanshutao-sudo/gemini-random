#!/usr/bin/env python3
"""MinIO Server Environment Config Security Auditor (V3 hardened)."""
import argparse, json, re, sys

ENV_REF_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")
ALLOWED_TLS = {"1.2", "1.3", "tls1.2", "tls1.3", "tlsv1.2", "tlsv1.3"}
CONSOLE_ADDR_RE = re.compile(r"--console-address(?:=|\s+)(\S+)")

def strip_value(raw_v):
    v = raw_v.strip()
    if not v:
        return ""
    if v[0] in ("'", '"'):
        q = v[0]
        end = v.find(q, 1)
        return v[1:end] if end != -1 else v[1:]
    return re.split(r"\s+#", v, maxsplit=1)[0].strip()

def parse_env(text):
    cfg = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip()] = (strip_value(v), lineno)
    return cfg

def audit_minio(text):
    cfg = parse_env(text)
    findings = []
    def add(rule, sev, ln, msg):
        findings.append({"rule": rule, "severity": sev, "line": ln, "message": msg})

    if "MINIO_ROOT_USER" in cfg:
        u, ln = cfg["MINIO_ROOT_USER"]
        if u.lower() in ("minioadmin", "admin", "root", ""):
            add("MINIO-001", "CRITICAL", ln, "Default or weak MINIO_ROOT_USER configured.")
    if "MINIO_ROOT_PASSWORD" in cfg:
        pw, ln = cfg["MINIO_ROOT_PASSWORD"]
        if not pw or pw.lower() in ("minioadmin", "password", "changeme") or (not ENV_REF_RE.match(pw) and len(pw) < 12):
            add("MINIO-002", "CRITICAL", ln, "Weak, default, or short MINIO_ROOT_PASSWORD (<12 chars) without secret reference.")
    if "MINIO_SERVER_URL" in cfg:
        url, ln = cfg["MINIO_SERVER_URL"]
        if url.lower().startswith("http://"):
            add("MINIO-003", "HIGH", ln, "MINIO_SERVER_URL uses unencrypted http:// transport.")
    if cfg.get("MINIO_PROMETHEUS_AUTH_TYPE", ("jwt", 0))[0].lower() == "public":
        add("MINIO-004", "HIGH", cfg["MINIO_PROMETHEUS_AUTH_TYPE"][1], "MINIO_PROMETHEUS_AUTH_TYPE=public exposes metrics without JWT auth.")
    if cfg.get("MINIO_BROWSER", ("on", 0))[0].lower() == "on":
        opts, ln = cfg.get("MINIO_OPTS", ("", cfg.get("MINIO_BROWSER", ("", 0))[1]))
        m = CONSOLE_ADDR_RE.search(opts)
        if m:
            addr = m.group(1)
            if addr.startswith(":") or addr.startswith("0.0.0.0:") or addr.startswith("[::]:"):
                add("MINIO-005", "MEDIUM", ln, f"MinIO web console bound to wildcard interface ({addr}); bind to internal IP or disable.")
    if "MINIO_TLS_MIN_VERSION" in cfg:
        ver, ln = cfg["MINIO_TLS_MIN_VERSION"]
        if ver.strip().lower() not in ALLOWED_TLS:
            add("MINIO-006", "HIGH", ln, f"Weak or unsupported MINIO_TLS_MIN_VERSION={ver}; enforce 1.2 or 1.3.")
    if cfg.get("MINIO_KMS_AUTO_ENCRYPTION", ("off", 0))[0].lower() != "on":
        add("MINIO-007", "MEDIUM", cfg.get("MINIO_KMS_AUTO_ENCRYPTION", ("", 0))[1], "MINIO_KMS_AUTO_ENCRYPTION is not enabled (on).")
    return findings

def self_test():
    bad = """
    MINIO_ROOT_USER="minioadmin"
    MINIO_ROOT_PASSWORD="minioadmin"
    MINIO_SERVER_URL="http://s3.internal:9000"
    MINIO_PROMETHEUS_AUTH_TYPE="public"
    MINIO_BROWSER="on"
    MINIO_OPTS="--console-address :9002"
    MINIO_TLS_MIN_VERSION="tls1.1"
    """
    good = """
    MINIO_ROOT_USER="s3_ops_svc"
    MINIO_ROOT_PASSWORD="${VAULT_MINIO_ROOT_PW}" # quoted ref with comment
    MINIO_SERVER_URL="https://s3.example.com"
    MINIO_PROMETHEUS_AUTH_TYPE="jwt"
    MINIO_BROWSER="on"
    MINIO_OPTS="--address 0.0.0.0:9000 --console-address 127.0.0.1:9001"
    MINIO_TLS_MIN_VERSION="TLSv1.3"
    MINIO_KMS_AUTO_ENCRYPTION="on"
    """
    f1 = {x["rule"] for x in audit_minio(bad)}
    f2 = audit_minio(good)
    assert f1 == {"MINIO-001", "MINIO-002", "MINIO-003", "MINIO-004", "MINIO-005", "MINIO-006", "MINIO-007"}, f"Got {f1}"
    assert len(f2) == 0, f"Expected 0 findings, got {f2}"
    print("MinIO auditor --self-test: 2/2 PASSED (V3)")

def main():
    ap = argparse.ArgumentParser(description="MinIO server env security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.file:
        ap.error("Provide a MinIO env file or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_minio(fh.read())
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    sys.exit(1 if res else 0)

if __name__ == "__main__":
    main()
