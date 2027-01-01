#!/usr/bin/env python3
"""P05: Ollama .env / systemd Environment Security & Resource Auditor (V3)."""
import argparse
import json
import sys
from urllib.parse import urlparse


def _parse_env_value(raw_v):
    v = raw_v.strip()
    if not v:
        return ""
    if v[0] in ("'", '"'):
        quote = v[0]
        buf = []
        i = 1
        while i < len(v):
            ch = v[i]
            if quote == '"' and ch == "\\" and i + 1 < len(v):
                nxt = v[i + 1]
                if nxt == "n":
                    buf.append("\n")
                else:
                    buf.append(nxt)
                i += 2
                continue
            if ch == quote:
                return "".join(buf)
            buf.append(ch)
            i += 1
        return "".join(buf)
    # Unquoted: strip inline comment starting with '#'
    if "#" in v:
        v = v.split("#", 1)[0].strip()
    return v


def parse_env_text(text):
    env = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        env[k] = (_parse_env_value(v), lineno)
    return env


def _extract_host(raw_host):
    val = raw_host.strip()
    if not val:
        return ""
    if val == "::1":
        return "::1"
    if val == "::":
        return "::"
    candidate = val if "://" in val else f"http://{val}"
    try:
        parsed = urlparse(candidate)
        return (parsed.hostname or "").lower()
    except ValueError:
        return val.lower()


def audit_ollama_env(text):
    env = parse_env_text(text)
    findings = []

    def add(sev, rule_id, key, msg, fix, line=None):
        findings.append({
            "severity": sev,
            "rule_id": rule_id,
            "key": key,
            "line": line,
            "message": msg,
            "remediation": fix,
        })

    # 1. OLLAMA_HOST exposure (Ollama has NO built-in authentication)
    if "OLLAMA_HOST" in env:
        val, ln = env["OLLAMA_HOST"]
        host = _extract_host(val)
        if host in ("127.0.0.1", "localhost", "::1"):
            pass
        elif host in ("0.0.0.0", "::", "*", "") or val.startswith(":"):
            add("CRITICAL", "OLLAMA-001", "OLLAMA_HOST",
                f"OLLAMA_HOST='{val}' binds Ollama's unauthenticated API to all interfaces.",
                "Bind to 127.0.0.1:11434 and expose only behind an authenticated reverse proxy / Tailscale.", ln)
        else:
            add("HIGH", "OLLAMA-002", "OLLAMA_HOST",
                f"OLLAMA_HOST='{val}' exposes unauthenticated inference API on non-loopback address '{host}'.",
                "Restrict firewall rules strictly or bind to 127.0.0.1:11434.", ln)

    # 2. OLLAMA_ORIGINS CORS wildcard (exact, scheme wildcard, or subdomain wildcard)
    if "OLLAMA_ORIGINS" in env:
        val, ln = env["OLLAMA_ORIGINS"]
        origins = [o.strip() for o in val.split(",") if o.strip()]
        if any(o == "*" or "*" in o for o in origins):
            add("HIGH", "OLLAMA-003", "OLLAMA_ORIGINS",
                f"OLLAMA_ORIGINS='{val}' uses a CORS wildcard allowing untrusted origins to invoke local Ollama API (DNS rebinding / CSRF model pull).",
                "Enumerate explicit trusted origins (e.g., http://localhost:3000) without wildcards.", ln)

    # 3. OLLAMA_DEBUG enabled in production
    if "OLLAMA_DEBUG" in env:
        val, ln = env["OLLAMA_DEBUG"]
        if val.lower() in ("1", "true", "yes", "on"):
            add("MEDIUM", "OLLAMA-004", "OLLAMA_DEBUG",
                "OLLAMA_DEBUG is enabled; verbose logs may leak prompt metadata and internal paths.",
                "Set OLLAMA_DEBUG=0 in production deployments.", ln)

    # 4. Unbounded concurrency / VRAM exhaustion checks
    if "OLLAMA_NUM_PARALLEL" in env:
        val, ln = env["OLLAMA_NUM_PARALLEL"]
        try:
            n = int(val)
            if n > 16 or n <= 0:
                add("MEDIUM", "OLLAMA-005", "OLLAMA_NUM_PARALLEL",
                    f"OLLAMA_NUM_PARALLEL={n} risks severe KV-cache VRAM exhaustion or invalid zero value.",
                    "Set OLLAMA_NUM_PARALLEL between 1 and 8 based on available GPU VRAM.", ln)
        except ValueError:
            add("LOW", "OLLAMA-005B", "OLLAMA_NUM_PARALLEL",
                f"OLLAMA_NUM_PARALLEL='{val}' is not a valid integer.",
                "Use a positive integer (e.g., 4).", ln)

    if "OLLAMA_MAX_LOADED_MODELS" in env:
        val, ln = env["OLLAMA_MAX_LOADED_MODELS"]
        try:
            n = int(val)
            if n > 8 or n <= 0:
                add("MEDIUM", "OLLAMA-006", "OLLAMA_MAX_LOADED_MODELS",
                    f"OLLAMA_MAX_LOADED_MODELS={n} can trigger OOM kills under multi-model traffic.",
                    "Cap OLLAMA_MAX_LOADED_MODELS to 1–4 depending on VRAM.", ln)
        except ValueError:
            add("LOW", "OLLAMA-006B", "OLLAMA_MAX_LOADED_MODELS",
                f"OLLAMA_MAX_LOADED_MODELS='{val}' is not a valid integer.",
                "Use a positive integer.", ln)

    # 5. OLLAMA_KEEP_ALIVE indefinite memory pinning
    if "OLLAMA_KEEP_ALIVE" in env:
        val, ln = env["OLLAMA_KEEP_ALIVE"]
        if val.strip() == "-1":
            add("LOW", "OLLAMA-007", "OLLAMA_KEEP_ALIVE",
                "OLLAMA_KEEP_ALIVE=-1 pins models in VRAM indefinitely even when idle.",
                "Use a bounded duration such as 5m or 30m on shared hosts.", ln)

    # 6. OLLAMA_MODELS world-writable / tmp path check (exact or subdirectory only)
    if "OLLAMA_MODELS" in env:
        val, ln = env["OLLAMA_MODELS"]
        norm = val.rstrip("/") if val != "/" else val
        if norm in ("/tmp", "/var/tmp") or norm.startswith(("/tmp/", "/var/tmp/")):
            add("HIGH", "OLLAMA-008", "OLLAMA_MODELS",
                f"OLLAMA_MODELS='{val}' stores model weights in a world-writable temporary directory (tampering/loss risk).",
                "Store models under a dedicated root/ollama-owned directory such as /var/lib/ollama/models.", ln)

    score = max(0, 100 - sum({"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def run_self_test():
    insecure = '''
# Bad Ollama prod env with quoted inline comment and subdomain wildcard
OLLAMA_HOST="0.0.0.0:11434" # bind all
OLLAMA_ORIGINS="https://*.evil.com,http://localhost:3000"
OLLAMA_DEBUG=1#noisy
OLLAMA_NUM_PARALLEL=64
OLLAMA_MAX_LOADED_MODELS=12
OLLAMA_KEEP_ALIVE=-1
OLLAMA_MODELS=/tmp/ollama_models
'''
    r1 = audit_ollama_env(insecure)
    rules1 = {f["rule_id"] for f in r1["findings"]}
    expected = {"OLLAMA-001", "OLLAMA-003", "OLLAMA-004", "OLLAMA-005", "OLLAMA-006", "OLLAMA-007", "OLLAMA-008"}
    assert expected.issubset(rules1), f"Missing rules: {expected - rules1}"
    assert r1["score"] == 0

    hardened = '''
OLLAMA_HOST=::1
OLLAMA_ORIGINS=http://localhost:3000
OLLAMA_DEBUG=0
OLLAMA_NUM_PARALLEL=4
OLLAMA_MAX_LOADED_MODELS=2
OLLAMA_KEEP_ALIVE=10m
OLLAMA_MODELS=/tmp2/models
'''
    r2 = audit_ollama_env(hardened)
    assert r2["total_findings"] == 0 and r2["score"] == 100, f"Unexpected findings: {r2}"

    # Malformed IPv6 / URL edge case (must not crash urlparse)
    r3 = audit_ollama_env("OLLAMA_HOST=http://[::1:bad:11434\nOLLAMA_NUM_PARALLEL=abc\n")
    assert r3["total_findings"] >= 2
    print(f"OLLAMA AUDITOR SELF-TEST PASS (V3): insecure={r1['total_findings']} findings (score={r1['score']}), hardened=0 findings (score=100)")


def main():
    ap = argparse.ArgumentParser(description="Audit Ollama .env / systemd environment configuration.")
    ap.add_argument("file", nargs="?", help="Path to .env file")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.file:
        ap.error("Provide a .env file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_ollama_env(fh.read())
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Score: {res['score']}/100 | Findings: {res['total_findings']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']} L{f['line']}): {f['message']}")
            print(f"  Fix: {f['remediation']}")
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]):
        sys.exit(1)


if __name__ == "__main__":
    main()
