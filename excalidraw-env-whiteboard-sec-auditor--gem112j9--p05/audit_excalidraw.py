#!/usr/bin/env python3
"""
Excalidraw Self-Hosted (.env) Security Auditor (P05).
Quote-aware dotenv parser and security posture checker for self-hosted
Excalidraw & excalidraw-room deployments.
"""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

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

def is_non_loopback_insecure(url: str) -> bool:
    if not url:
        return False
    p = urlparse(url)
    if p.scheme.lower() not in ("http", "ws"):
        return False
    host = (p.hostname or "").lower()
    return host not in LOOPBACK_HOSTS

def audit_env(env: dict) -> dict:
    findings = []

    def add(rule_id, severity, key, message, remediation):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "key": key,
            "message": message,
            "remediation": remediation,
        })

    # 1. Wildcard CORS on excalidraw-room
    cors = env.get("CORS_ORIGIN", "").strip()
    if cors == "*":
        add("EXC-001", "HIGH", "CORS_ORIGIN",
            "Wildcard CORS_ORIGIN='*' allows arbitrary origins to connect to collaboration rooms.",
            "Restrict CORS_ORIGIN to your exact Excalidraw frontend origin (e.g. https://draw.example.com).")

    # 2. Cleartext WebSocket / Backend URLs on non-loopback hosts
    for key in ("VITE_APP_WS_SERVER_URL", "VITE_APP_BACKEND_V2_GET_URL", "VITE_APP_BACKEND_V2_POST_URL"):
        val = env.get(key, "")
        if is_non_loopback_insecure(val):
            add("EXC-002", "HIGH", key,
                f"Cleartext transport URL '{val}' exposes room metadata and payloads in transit.",
                f"Use https:// or wss:// with TLS 1.2+ for {key}.")

    # 3. Exposed Firebase credentials or overly broad config
    fb = env.get("VITE_APP_FIREBASE_CONFIG", "").strip()
    if fb:
        try:
            fb_obj = json.loads(fb)
            if not isinstance(fb_obj, dict):
                add("EXC-005", "LOW", "VITE_APP_FIREBASE_CONFIG",
                    "VITE_APP_FIREBASE_CONFIG must be a JSON object.",
                    "Provide a valid Firebase JSON object or unset VITE_APP_FIREBASE_CONFIG if unused.")
            else:
                if str(fb_obj.get("databaseURL", "")).lower().startswith("http://"):
                    add("EXC-003", "MEDIUM", "VITE_APP_FIREBASE_CONFIG",
                        "Firebase databaseURL uses cleartext http://.",
                        "Use an https:// Firebase databaseURL and lock down Firestore/RTDB security rules.")
                if "private_key" in fb_obj:
                    add("EXC-004", "CRITICAL", "VITE_APP_FIREBASE_CONFIG",
                        "Service account private_key embedded in frontend VITE_APP_FIREBASE_CONFIG!",
                        "Remove private_key immediately; VITE_ variables are bundled into client-side JavaScript.")
        except json.JSONDecodeError:
            add("EXC-005", "LOW", "VITE_APP_FIREBASE_CONFIG",
                "VITE_APP_FIREBASE_CONFIG is not valid JSON.",
                "Provide valid JSON or unset VITE_APP_FIREBASE_CONFIG if unused.")

    # 4. Telemetry / external library exposure
    if env.get("VITE_APP_DISABLE_TRACKING", "").lower() not in ("true", "1"):
        add("EXC-006", "LOW", "VITE_APP_DISABLE_TRACKING",
            "Tracking is not explicitly disabled (VITE_APP_DISABLE_TRACKING != true).",
            "Set VITE_APP_DISABLE_TRACKING=true for privacy-hardened self-hosted deployments.")

    # 5. NODE_ENV check
    node_env = env.get("NODE_ENV", "").lower()
    if node_env and node_env != "production":
        add("EXC-007", "MEDIUM", "NODE_ENV",
            f"NODE_ENV is set to '{node_env}' instead of 'production'.",
            "Set NODE_ENV=production in production deployments to disable verbose stack traces.")

    # 6. Debug logging enabled
    if env.get("DEBUG", "").strip():
        add("EXC-008", "LOW", "DEBUG",
            "DEBUG logging is enabled and may leak room IDs or client headers into logs.",
            "Unset DEBUG in production environments.")

    weights = {"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}

def run_self_test():
    insecure = '''
    # Demo insecure self-hosted Excalidraw config
    export\tCORS_ORIGIN="*" # trailing comment after quote
    VITE_APP_WS_SERVER_URL=ws://draw.corp.example.com:3002 # inline comment
    VITE_APP_BACKEND_V2_POST_URL="http://api.corp.example.com/v2/post/"
    VITE_APP_FIREBASE_CONFIG='{"apiKey":"abc","databaseURL":"HTTP://db.example.com","private_key":"-----BEGIN PRIVATE KEY-----"}'
    NODE_ENV=development
    DEBUG=socket.io:*
    '''
    res_bad = audit_env(parse_dotenv(insecure))
    ids_bad = {f["rule_id"] for f in res_bad["findings"]}
    assert {"EXC-001", "EXC-002", "EXC-003", "EXC-004", "EXC-006", "EXC-007", "EXC-008"}.issubset(ids_bad), ids_bad
    assert res_bad["score"] <= 20, res_bad["score"]

    non_dict = audit_env(parse_dotenv('VITE_APP_FIREBASE_CONFIG="[1,2,3]"\nVITE_APP_DISABLE_TRACKING=true\nNODE_ENV=production'))
    assert any(f["rule_id"] == "EXC-005" for f in non_dict["findings"]), non_dict

    hardened = '''
    CORS_ORIGIN="https://draw.example.com" # allowed origin
    VITE_APP_WS_SERVER_URL="wss://ws.draw.example.com"
    VITE_APP_BACKEND_V2_GET_URL="https://api.draw.example.com/v2/get/"
    VITE_APP_BACKEND_V2_POST_URL="https://api.draw.example.com/v2/post/"
    VITE_APP_DISABLE_TRACKING=true
    NODE_ENV=production
    '''
    res_good = audit_env(parse_dotenv(hardened))
    assert res_good["findings_count"] == 0 and res_good["score"] == 100, res_good

    loopback = '''
    CORS_ORIGIN="http://localhost:3000"
    VITE_APP_WS_SERVER_URL=ws://[::1]:3002
    VITE_APP_DISABLE_TRACKING=true
    NODE_ENV=production
    '''
    res_local = audit_env(parse_dotenv(loopback))
    assert res_local["findings_count"] == 0, res_local
    print(f"EXCALIDRAW AUDITOR SELF-TEST PASS (insecure_score={res_bad['score']}, hardened_score={res_good['score']})")

def main():
    ap = argparse.ArgumentParser(description="Audit self-hosted Excalidraw .env configuration.")
    ap.add_argument("env_file", nargs="?", help="Path to .env file")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test or not args.env_file:
        run_self_test()
        return
    env = parse_dotenv(Path(args.env_file).read_text(encoding="utf-8"))
    print(json.dumps(audit_env(env), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
