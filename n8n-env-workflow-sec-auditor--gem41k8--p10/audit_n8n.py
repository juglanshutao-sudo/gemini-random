#!/usr/bin/env python3
"""n8n Workflow Automation .env Static Security Auditor."""
import argparse, ipaddress, json, re, sys

def is_loopback(addr: str) -> bool:
    s = addr.strip()
    if not s:
        return False
    try:
        return ipaddress.ip_address(s.strip("[]")).is_loopback
    except ValueError:
        pass
    if s.startswith(":"):
        return False
    host = s.rsplit(":", 1)[0].strip("[]") if ":" in s else s
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False

def is_env_ref(val: str) -> bool:
    return bool(re.fullmatch(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}|\$[A-Za-z_][A-Za-z0-9_]*", val.strip()))

def parse_env(raw: str) -> dict:
    env = {}
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        if s.startswith("export "):
            s = s[7:].strip()
        k, v = s.split("=", 1)
        v = v.strip()
        if not (v.startswith('"') or v.startswith("'")):
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        else:
            q = v[0]
            end = v.find(q, 1)
            if end != -1:
                v = v[1:end]
        env[k.strip()] = v
    return env

WEAK = {"changeme", "secret", "n8n", "password", "1234567890123456"}

def audit_env(raw: str) -> dict:
    env = parse_env(raw)
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    ek = env.get("N8N_ENCRYPTION_KEY", "")
    if not ek:
        add("N8N-001", "CRITICAL", "N8N_ENCRYPTION_KEY is unset; credentials rely on ephemeral auto-generated key.", "Set a persistent 32+ char random N8N_ENCRYPTION_KEY via secret manager.")
    elif not is_env_ref(ek) and (len(ek) < 24 or len(set(ek)) < 6 or ek.lower() in WEAK):
        add("N8N-002", "CRITICAL", "N8N_ENCRYPTION_KEY is weak or short.", "Use a 32+ char high-entropy encryption key.")

    if env.get("N8N_SECURE_COOKIE", "true").lower() in {"false", "0", "no"}:
        add("N8N-003", "HIGH", "N8N_SECURE_COOKIE=false allows session cookies over plaintext HTTP.", "Set N8N_SECURE_COOKIE=true behind HTTPS.")

    if env.get("N8N_PROTOCOL", "https").lower().startswith("http") and not env.get("N8N_PROTOCOL", "https").lower().startswith("https"):
        add("N8N-004", "HIGH", "N8N_PROTOCOL=http configures cleartext webhook/UI URLs.", "Use N8N_PROTOCOL=https.")

    if env.get("N8N_BLOCK_ENV_ACCESS_IN_NODE", "true").lower() in {"false", "0", "no"}:
        add("N8N-005", "CRITICAL", "N8N_BLOCK_ENV_ACCESS_IN_NODE=false lets Code nodes read process.env secrets.", "Set N8N_BLOCK_ENV_ACCESS_IN_NODE=true.")

    builtin_items = [x.strip() for x in env.get("NODE_FUNCTION_ALLOW_BUILTIN", "").split(",") if x.strip()]
    if any(b in {"*", "child_process", "fs", "vm", "net", "dgram"} for b in builtin_items):
        add("N8N-008", "HIGH", "Dangerous Node.js built-in module(s) allowed in Code nodes (RCE/FS risk).", "Remove *, child_process, fs, vm, and net from NODE_FUNCTION_ALLOW_BUILTIN.")
    ext_items = [x.strip() for x in env.get("NODE_FUNCTION_ALLOW_EXTERNAL", "").split(",") if x.strip()]
    if "*" in ext_items:
        add("N8N-006", "HIGH", "NODE_FUNCTION_ALLOW_EXTERNAL=* allows arbitrary npm module imports in Code nodes.", "Allowlist only specific required packages.")

    if env.get("N8N_LOG_LEVEL", "").lower() == "debug":
        add("N8N-007", "LOW", "N8N_LOG_LEVEL=debug may expose workflow payloads in logs.", "Use info or warn in production.")

    pen = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(pen[x["severity"]] for x in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}

VULN = """
N8N_ENCRYPTION_KEY=changeme
N8N_SECURE_COOKIE=false # local test
N8N_PROTOCOL=http
N8N_BLOCK_ENV_ACCESS_IN_NODE=false
NODE_FUNCTION_ALLOW_EXTERNAL=*
N8N_LOG_LEVEL=debug
"""
HARD = """
N8N_ENCRYPTION_KEY=${N8N_ENC_KEY}
N8N_SECURE_COOKIE=true
N8N_PROTOCOL=https
N8N_BLOCK_ENV_ACCESS_IN_NODE=true
NODE_FUNCTION_ALLOW_EXTERNAL=lodash
N8N_LOG_LEVEL=warn
"""

def run_self_test():
    rv = audit_env(VULN)
    rh = audit_env(HARD)
    v_ids = {x["id"] for x in rv["findings"]}
    assert {"N8N-002", "N8N-003", "N8N-004", "N8N-005", "N8N-006", "N8N-007"}.issubset(v_ids), rv
    assert rh["finding_count"] == 0 and rh["score"] == 100, rh
    print("[PASS] n8n .env auditor self-test (2/2 assertions)")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or not args.file:
        run_self_test()
    else:
        with open(args.file, "r", encoding="utf-8") as f:
            print(json.dumps(audit_env(f.read()), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
