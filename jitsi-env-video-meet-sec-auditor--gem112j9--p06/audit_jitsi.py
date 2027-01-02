#!/usr/bin/env python3
"""
Jitsi Meet Docker (.env) Security Auditor (P06).
Quote-aware dotenv parser and security posture checker for self-hosted
docker-jitsi-meet deployments.
"""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

WEAK_DEFAULTS = {"", "changeme", "password", "secret", "jitsi", "123456", "default", "my_jwt_secret"}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}

def _extract_quoted_value(val: str) -> str:
    quote = val[0]
    out = []
    i = 1
    n = len(val)
    while i < n:
        ch = val[i]
        if quote == '"' and ch == "\\" and i + 1 < n:
            nxt = val[i + 1]
            if nxt == "n":
                out.append("\n")
            elif nxt == '"':
                out.append('"')
            elif nxt == "\\":
                out.append("\\")
            else:
                out.append("\\" + nxt)
            i += 2
            continue
        if ch == quote:
            return "".join(out)
        out.append(ch)
        i += 1
    return val

def parse_dotenv(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if val and val[0] in ("'", '"'):
            val = _extract_quoted_value(val)
        else:
            val = re.sub(r"\s+#.*$", "", val).strip()
        env[key] = val
    return env

def audit_jitsi_env(env: dict) -> dict:
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "message": message,
            "remediation": remediation,
        })

    # 1. Room creation authentication
    if env.get("ENABLE_AUTH", "0") != "1":
        add("JIT-001", "HIGH", "ENABLE_AUTH",
            "ENABLE_AUTH is not set to 1; anyone on the internet can create and host rooms.",
            "Set ENABLE_AUTH=1 and configure AUTH_TYPE (internal, jwt, or ldap).")

    # 2. HTTPS disabled or cleartext PUBLIC_URL
    if env.get("DISABLE_HTTPS", "0") == "1":
        add("JIT-002", "CRITICAL", "DISABLE_HTTPS",
            "DISABLE_HTTPS=1 disables TLS termination on Jitsi web frontend.",
            "Set DISABLE_HTTPS=0 (or terminate TLS via a trusted reverse proxy and keep PUBLIC_URL https://).")

    pub_url = env.get("PUBLIC_URL", "")
    if pub_url:
        p = urlparse(pub_url)
        if p.scheme.lower() == "http" and (p.hostname or "").lower() not in LOOPBACK_HOSTS:
            add("JIT-003", "HIGH", "PUBLIC_URL",
                f"PUBLIC_URL '{pub_url}' uses cleartext http://; WebRTC getUserMedia requires secure contexts.",
                "Change PUBLIC_URL to https://<your-domain>.")

    if env.get("ENABLE_HTTP_REDIRECT", "0") != "1" and env.get("DISABLE_HTTPS", "0") != "1":
        add("JIT-004", "LOW", "ENABLE_HTTP_REDIRECT",
            "ENABLE_HTTP_REDIRECT is not enabled (1); HTTP visitors are not redirected to HTTPS.",
            "Set ENABLE_HTTP_REDIRECT=1.")

    # 3. Internal XMPP / component secrets strength (core Jicofo & JVB required; optional add-ons checked if set)
    for skey in ("JICOFO_AUTH_PASSWORD", "JVB_AUTH_PASSWORD"):
        val = env.get(skey, "")
        if val.lower() in WEAK_DEFAULTS or len(val) < 16:
            add("JIT-005", "HIGH", skey,
                f"{skey} is missing, empty, weak/default, or shorter than 16 characters.",
                f"Generate a >=32-char random hex secret (e.g. via gen-passwords.sh) for {skey}.")
    for skey in ("JIGASI_XMPP_PASSWORD", "JIBRI_RECORDER_PASSWORD"):
        if skey in env:
            val = env[skey]
            if val.lower() in WEAK_DEFAULTS or len(val) < 16:
                add("JIT-005", "HIGH", skey,
                    f"{skey} is empty, weak/default, or shorter than 16 characters.",
                    f"Generate a >=32-char random hex secret (e.g. via gen-passwords.sh) for {skey}.")

    # 4. JWT configuration check
    if env.get("AUTH_TYPE", "").lower() == "jwt":
        jwt_sec = env.get("JWT_APP_SECRET", "")
        if jwt_sec.lower() in WEAK_DEFAULTS or len(jwt_sec) < 32:
            add("JIT-006", "CRITICAL", "JWT_APP_SECRET",
                "JWT authentication is enabled with a weak or <32-char JWT_APP_SECRET.",
                "Use at least 256 bits (32+ random bytes) for JWT_APP_SECRET.")
        if env.get("JWT_ALLOW_EMPTY", "0") == "1":
            add("JIT-007", "HIGH", "JWT_ALLOW_EMPTY",
                "JWT_ALLOW_EMPTY=1 allows unauthenticated joins without a valid JWT.",
                "Set JWT_ALLOW_EMPTY=0.")

    # 5. Unrestricted guests without lobby
    if env.get("ENABLE_AUTH", "0") == "1" and env.get("ENABLE_GUESTS", "0") == "1" and env.get("ENABLE_LOBBY", "1") == "0":
        add("JIT-008", "MEDIUM", "ENABLE_LOBBY",
            "Guest access is enabled while ENABLE_LOBBY=0 disables waiting-room moderation.",
            "Set ENABLE_LOBBY=1 so moderators can vet guest participants.")

    weights = {"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}

def run_self_test():
    insecure = '''
    ENABLE_AUTH=0 # open room creation
    DISABLE_HTTPS=1
    PUBLIC_URL=http://meet.example.org
    JICOFO_AUTH_PASSWORD="changeme" # inline comment
    AUTH_TYPE=jwt
    JWT_APP_SECRET=my_jwt_secret
    JWT_ALLOW_EMPTY=1
    '''
    res_bad = audit_jitsi_env(parse_dotenv(insecure))
    ids = {f["rule_id"] for f in res_bad["findings"]}
    assert {"JIT-001", "JIT-002", "JIT-003", "JIT-005", "JIT-006", "JIT-007"}.issubset(ids), ids
    assert sum(1 for f in res_bad["findings"] if f["rule_id"] == "JIT-005") == 2, "Missing JVB_AUTH_PASSWORD must also be flagged"
    assert res_bad["score"] == 0, res_bad["score"]

    hardened = '''
    ENABLE_AUTH=1
    ENABLE_GUESTS=1
    ENABLE_LOBBY=1
    AUTH_TYPE=jwt
    JWT_APP_SECRET="9f4c8a2d7e1b6035a9c4f82e1d7b5a3c9e0f2b4d6a8c1e3f5b7d9a0c2e4f6a8b" # 64-hex
    JWT_ALLOW_EMPTY=0
    DISABLE_HTTPS=0
    ENABLE_HTTP_REDIRECT=1
    PUBLIC_URL="https://meet.example.org"
    JICOFO_AUTH_PASSWORD="a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6"
    JVB_AUTH_PASSWORD="f6e5d4c3b2a1f6e5d4c3b2a1f6e5d4c3"
    '''
    res_good = audit_jitsi_env(parse_dotenv(hardened))
    assert res_good["findings_count"] == 0 and res_good["score"] == 100, res_good

    ipv6_local = hardened.replace("https://meet.example.org", "http://[::1]:8000")
    res_v6 = audit_jitsi_env(parse_dotenv(ipv6_local))
    assert res_v6["findings_count"] == 0, res_v6
    print(f"JITSI AUDITOR SELF-TEST PASS (insecure_score={res_bad['score']}, hardened_score={res_good['score']})")

def main():
    ap = argparse.ArgumentParser(description="Audit docker-jitsi-meet .env configuration.")
    ap.add_argument("env_file", nargs="?", help="Path to .env file")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test or not args.env_file:
        run_self_test()
        return
    env = parse_dotenv(Path(args.env_file).read_text(encoding="utf-8"))
    print(json.dumps(audit_jitsi_env(env), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
