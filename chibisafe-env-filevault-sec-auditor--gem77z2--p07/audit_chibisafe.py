#!/usr/bin/env python3
"""Chibisafe .env File Vault Security Auditor (Batch 77 P07)."""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

def parse_env_text(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export ") or line.startswith("export	"):
            line = line[6:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip()
        if not k:
            continue
        if v and v[0] in ("'", '"'):
            q = v[0]
            out = []
            i = 1
            n = len(v)
            closed = False
            while i < n:
                ch = v[i]
                if q == '"' and ch == "\\" and i + 1 < n:
                    nxt = v[i + 1]
                    if nxt == "n":
                        out.append("\n")
                    elif nxt == "t":
                        out.append("\t")
                    elif nxt in ('"', "\\"):
                        out.append(nxt)
                    else:
                        out.append("\\" + nxt)
                    i += 2
                    continue
                if ch == q:
                    closed = True
                    break
                out.append(ch)
                i += 1
            v = "".join(out) if closed else v
        else:
            out = []
            for i, ch in enumerate(v):
                if ch == "#" and i > 0 and v[i - 1].isspace():
                    break
                out.append(ch)
            v = "".join(out).strip()
        env[k] = v
    return env

def is_weak_secret(val: str, min_len: int = 24) -> bool:
    s = (val or "").strip()
    if len(s) < min_len:
        return True
    low = s.lower()
    weak_tokens = ("changeme", "secret", "password", "example", "default", "inventree", "wekan", "chibisafe", "koel", "test", "123456", "your_", "replace_me", "dummy")
    if any(t in low for t in weak_tokens):
        return True
    if len(set(s)) < 8:
        return True
    return False

def is_loopback_host(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    if not h:
        return False
    return h in ("localhost", "127.0.0.1", "::1", "db", "postgres", "mysql", "mariadb", "mongo", "mongodb", "redis")


def audit_chibisafe(env: dict) -> dict:
    findings = []
    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    base_url = env.get("BASE_URL", env.get("DOMAIN", "")).strip()
    if base_url:
        u = urlparse(base_url if "://" in base_url else "http://" + base_url)
        if u.scheme != "https" and not is_loopback_host(u.hostname or ""):
            add("CHB-01", "HIGH", "Non-HTTPS BASE_URL / DOMAIN",
                f"Configured URL '{base_url}' serves file uploads and tokens without TLS.",
                "Serve Chibisafe exclusively via https://.")

    secret = env.get("SECRET", env.get("JWT_SECRET", "")).strip()
    if is_weak_secret(secret, 32):
        add("CHB-02", "CRITICAL", "Missing or weak JWT/session SECRET",
            f"SECRET length={len(secret)} is below 32-char high-entropy threshold.",
            "Set a 64-char cryptographically random SECRET.")

    pub = env.get("PUBLIC_MODE", env.get("ENABLE_PUBLIC_UPLOAD", "false")).lower()
    if pub in ("true", "1", "yes"):
        add("CHB-03", "HIGH", "Unauthenticated public uploads enabled",
            "PUBLIC_MODE=true allows anonymous users to upload arbitrary files to your vault.",
            "Set PUBLIC_MODE=false unless running a strictly sandboxed public host.")

    reg = env.get("ALLOW_REGISTRATION", env.get("USER_ACCOUNTS", "")).lower()
    if reg in ("true", "1", "yes"):
        add("CHB-04", "MEDIUM", "Open user registration enabled",
            "ALLOW_REGISTRATION=true allows arbitrary account creation.",
            "Disable open registration or gate with invite codes.")

    blocked = [x.strip().lower().lstrip(".") for x in env.get("BLOCKED_EXTENSIONS", "").split(",") if x.strip()]
    dangerous = {"html", "htm", "svg", "js", "xhtml", "xml", "mjs", "shtml"}
    missing = sorted(dangerous - set(blocked))
    if missing:
        add("CHB-05", "HIGH", "Dangerous web/XSS file extensions not blocked",
            f"BLOCKED_EXTENSIONS is missing: {', '.join(missing)} (stored-XSS risk if served inline).",
            "Add .html,.htm,.svg,.js to BLOCKED_EXTENSIONS and serve uploads from an isolated sandbox domain.")

    rl_max = env.get("RATE_LIMIT_MAX", "").strip()
    if not rl_max or not rl_max.isdigit() or int(rl_max) <= 0 or int(rl_max) > 500:
        add("CHB-06", "MEDIUM", "Missing or overly permissive upload rate limit",
            f"RATE_LIMIT_MAX='{rl_max or 'unset'}' risks storage exhaustion / DoS.",
            "Configure RATE_LIMIT_WINDOW and RATE_LIMIT_MAX (e.g., <=100 requests/window).")

    s3_ep = env.get("S3_ENDPOINT", "").strip()
    if s3_ep.lower().startswith("http://") and not is_loopback_host(urlparse(s3_ep).hostname or ""):
        add("CHB-07", "HIGH", "Plaintext HTTP S3_ENDPOINT",
            f"S3_ENDPOINT='{s3_ep}' transmits object payloads and SigV4 requests over HTTP.",
            "Use https:// for remote S3/R2/MinIO endpoints.")

    s3_sk = env.get("S3_SECRET_KEY", "").strip()
    if s3_sk and is_weak_secret(s3_sk, 20):
        add("CHB-08", "HIGH", "Weak or placeholder S3_SECRET_KEY",
            "S3_SECRET_KEY appears to be a placeholder or low-entropy value.",
            "Generate an IAM key with least-privilege bucket policy.")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"tool": "chibisafe-env-filevault-sec-auditor", "score": score, "finding_count": len(findings), "findings": findings}

def self_test():
    bad = """
BASE_URL=http://files.example.com
SECRET=chibisafe_default
PUBLIC_MODE=true
ALLOW_REGISTRATION=true
BLOCKED_EXTENSIONS=.exe,.bat
RATE_LIMIT_MAX=2000
S3_ENDPOINT=http://s3.remote.example.com
S3_SECRET_KEY=changeme
"""
    good = """
BASE_URL=https://files.example.com
SECRET=X9$kL2#mP7!vR4@nQ8^wT3&bC5*fH1(yJ6)zD0_sA9+uE4
PUBLIC_MODE=false
ALLOW_REGISTRATION=false
BLOCKED_EXTENSIONS=.html,.htm,.svg,.js,.xhtml,.xml,.mjs,.shtml,.exe,.sh
RATE_LIMIT_MAX=60
S3_ENDPOINT=https://s3.remote.example.com
S3_SECRET_KEY=A7#kM9!pL3$vR6@xN2^wQ8&tB4
"""
    rb = audit_chibisafe(parse_env_text(bad))
    rg = audit_chibisafe(parse_env_text(good))
    assert rb["finding_count"] == 8 and rb["score"] == 0, rb
    assert rg["finding_count"] == 0 and rg["score"] == 100, rg
    print(f"P07 CHIBISAFE SELF-TEST PASS: bad={rb['finding_count']} good={rg['score']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    elif args.file:
        res = audit_chibisafe(parse_env_text(Path(args.file).read_text(encoding="utf-8")))
        print(json.dumps(res, indent=2))
        sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)
    else:
        ap.print_help()
