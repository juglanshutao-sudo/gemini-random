#!/usr/bin/env python3
"""
P07: Dozzle Real-Time Docker Log Viewer (.env) Security Auditor
Batch: 20270101-gem-74w8 (gem74w8)
"""
import argparse, ipaddress, json, re, sys
from pathlib import Path

LOOPBACK = {"localhost", "127.0.0.1", "::1"}

def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export\s+", "", line)
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if v and v[0] == "'":
            end = v.find("'", 1)
            v = v[1:end] if end != -1 else v[1:]
        elif v and v[0] == '"':
            i, out = 1, []
            escapes = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}
            while i < len(v):
                if v[i] == "\\" and i + 1 < len(v):
                    out.append(escapes.get(v[i + 1], v[i + 1]))
                    i += 2
                    continue
                if v[i] == '"':
                    break
                out.append(v[i])
                i += 1
            v = "".join(out)
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        env[k] = v
    return env


def audit_env(env: dict) -> list:
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    addr = env.get("DOZZLE_ADDR", ":8080").strip()
    try:
        ipaddress.ip_address(addr.strip("[]"))
        host = addr.strip("[]").lower()
    except ValueError:
        host = addr.rsplit(":", 1)[0].strip("[]").lower() if ":" in addr else addr.lower()
    exposed = host not in LOOPBACK
    auth_prov = env.get("DOZZLE_AUTH_PROVIDER", "none").strip().lower()

    if exposed and auth_prov in {"", "none"}:
        add("DOZ-EXPOSED-NOAUTH", "CRITICAL", f"Dozzle listens on '{addr}' with DOZZLE_AUTH_PROVIDER='{auth_prov}'.",
            "Set DOZZLE_AUTH_PROVIDER=simple or forward-proxy, or bind DOZZLE_ADDR=127.0.0.1:8080.")

    if env.get("DOZZLE_ENABLE_SHELL", "false").strip().lower() in {"true", "1"}:
        add("DOZ-SHELL-ENABLED", "CRITICAL", "DOZZLE_ENABLE_SHELL=true grants interactive container shell exec via web UI.",
            "Disable DOZZLE_ENABLE_SHELL=false in production unless strictly MFA-gated.")

    if env.get("DOZZLE_ENABLE_ACTIONS", "false").strip().lower() in {"true", "1"} and auth_prov in {"", "none"}:
        add("DOZ-ACTIONS-NOAUTH", "CRITICAL", "DOZZLE_ENABLE_ACTIONS=true allows unauthenticated container start/stop/restart.",
            "Enable authentication or set DOZZLE_ENABLE_ACTIONS=false.")

    remote_host = env.get("DOZZLE_REMOTE_HOST", "").strip()
    if remote_host and "tcp://" in remote_host.lower() and (not env.get("DOZZLE_KEY") or not env.get("DOZZLE_CERT")):
        add("DOZ-REMOTE-PLAINTEXT-TCP", "HIGH", "DOZZLE_REMOTE_HOST uses tcp:// without TLS client key/cert (DOZZLE_KEY).",
            "Use mTLS certificates or Dozzle Agent over TLS instead of raw tcp:// Docker sockets.")

    if auth_prov == "forward-proxy" and not env.get("DOZZLE_AUTH_HEADER_USER"):
        add("DOZ-PROXY-NO-HEADER", "MEDIUM", "DOZZLE_AUTH_PROVIDER=forward-proxy without explicit DOZZLE_AUTH_HEADER_USER.",
            "Explicitly configure DOZZLE_AUTH_HEADER_USER (e.g., Remote-User) and restrict upstream proxy.")

    if env.get("DOZZLE_LEVEL", "info").strip().lower() == "debug":
        add("DOZ-DEBUG-LOG", "LOW", "DOZZLE_LEVEL=debug increases log verbosity in production.",
            "Set DOZZLE_LEVEL=info or warn.")

    return findings

def self_test() -> int:
    insecure = """
DOZZLE_ADDR=0.0.0.0:8080
DOZZLE_AUTH_PROVIDER=none
DOZZLE_ENABLE_SHELL=true
DOZZLE_ENABLE_ACTIONS=true
DOZZLE_REMOTE_HOST="tcp://10.0.0.5:2375|prod" # unencrypted docker socket
DOZZLE_LEVEL=debug
"""
    hardened = """
DOZZLE_ADDR=127.0.0.1:8080
DOZZLE_AUTH_PROVIDER=forward-proxy
DOZZLE_AUTH_HEADER_USER=Remote-User
DOZZLE_ENABLE_SHELL=false
DOZZLE_ENABLE_ACTIONS=false
DOZZLE_LEVEL=info
"""
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 5, f"Expected 5, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"DOZZLE SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0

def main():
    ap = argparse.ArgumentParser(description="Dozzle .env Security Auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: sys.exit(self_test())
    if not args.env_file: ap.error("Provide .env path or --self-test")
    try:
        text = Path(args.env_file).read_text(encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr); sys.exit(2)
    findings = audit_env(parse_env(text))
    if args.json: print(json.dumps(findings, indent=2))
    else:
        for f in findings: print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)

if __name__ == "__main__":
    main()
