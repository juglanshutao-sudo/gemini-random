#!/usr/bin/env python3
"""Wekan .env Kanban Security & Deployment Auditor (Batch 77 P06)."""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs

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


def audit_wekan(env: dict) -> dict:
    findings = []
    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    root_url = env.get("ROOT_URL", "").strip()
    if not root_url:
        add("WKN-01", "HIGH", "Missing ROOT_URL", "ROOT_URL is unset, breaking OAuth/CORS origin checks.", "Set ROOT_URL=https://boards.example.com.")
    else:
        u = urlparse(root_url)
        if u.scheme != "https" and not is_loopback_host(u.hostname or ""):
            add("WKN-02", "HIGH", "Non-HTTPS ROOT_URL", f"ROOT_URL='{root_url}' exposes Meteor DDP tokens in plaintext.", "Use HTTPS behind a TLS-terminating reverse proxy.")

    mongo = env.get("MONGO_URL", "").strip()
    if mongo:
        try:
            mu = urlparse(mongo)
        except ValueError:
            mu = None
        if mu is None:
            add("WKN-03", "CRITICAL", "Malformed MONGO_URL",
                "MONGO_URL could not be parsed as a valid MongoDB URI.",
                "Provide a valid authenticated MongoDB URI with TLS enabled.")
        else:
            qs = parse_qs(mu.query)
            if not mu.username or not mu.password:
                add("WKN-03", "CRITICAL", "Unauthenticated MongoDB connection string",
                    "MONGO_URL omits username/password credentials.",
                    "Enable MongoDB SCRAM-SHA-256 auth and supply strong credentials in MONGO_URL.")
            elif is_weak_secret(mu.password, 14):
                add("WKN-04", "HIGH", "Weak MongoDB password in MONGO_URL",
                    "MongoDB password fails minimum complexity/length (>=14).",
                    "Rotate MongoDB user password to >=20 random characters.")
            if not is_loopback_host(mu.hostname or ""):
                tls_ok = any(k.lower() in ("tls", "ssl") and qs[k][0].lower() in ("true", "1") for k in qs)
                if not tls_ok and not mongo.lower().startswith("mongodb+srv://"):
                    add("WKN-05", "HIGH", "Remote MongoDB connection without TLS",
                        f"Remote MongoDB host '{mu.hostname}' lacks tls=true.",
                        "Append ?tls=true or use mongodb+srv:// with TLS enabled.")

    cors = env.get("CORS", "").strip()
    if "*" in [c.strip() for c in cors.split(",")]:
        add("WKN-06", "HIGH", "Wildcard CORS header enabled",
            "CORS=* permits cross-origin API reads from untrusted sites.",
            "Set CORS to your specific trusted origin or leave unset.")

    bp = env.get("BROWSER_POLICY_ENABLED", "true").lower()
    if bp in ("false", "0", "no", "off"):
        add("WKN-07", "HIGH", "Meteor Browser Policy (CSP) disabled",
            "BROWSER_POLICY_ENABLED=false disables Content-Security-Policy protections against XSS.",
            "Set BROWSER_POLICY_ENABLED=true.")

    with_api = env.get("WITH_API", "false").lower()
    if with_api in ("true", "1", "yes"):
        add("WKN-08", "LOW", "REST API surface enabled",
            "WITH_API=true exposes Wekan REST endpoints; ensure reverse-proxy rate limiting and token hygiene.",
            "Disable WITH_API=false if unused, or enforce rate-limiting at reverse proxy.")

    debug = env.get("DEBUG", "false").lower()
    if debug in ("true", "1", "yes"):
        add("WKN-09", "MEDIUM", "DEBUG logging enabled",
            "DEBUG=true may log sensitive board payloads and auth headers.",
            "Set DEBUG=false in production.")

    mail_url = env.get("MAIL_URL", "").strip()
    if mail_url.lower().startswith("smtp://") and not is_loopback_host(urlparse(mail_url).hostname or ""):
        add("WKN-10", "MEDIUM", "Unencrypted smtp:// MAIL_URL to remote host",
            "MAIL_URL uses plaintext smtp:// instead of smtps://.",
            "Switch to smtps:// (port 465) or verified STARTTLS.")

    reg = env.get("DISABLE_REGISTRATION", "").lower()
    if reg in ("", "false", "0", "no", "off"):
        add("WKN-11", "MEDIUM", "Open public self-registration enabled",
            "DISABLE_REGISTRATION=false allows arbitrary users to register accounts.",
            "Set DISABLE_REGISTRATION=true for private team Kanban instances.")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"tool": "wekan-env-kanban-sec-auditor", "score": score, "finding_count": len(findings), "findings": findings}

def self_test():
    bad = """
export ROOT_URL="http://boards.example.com"
MONGO_URL=mongodb://10.0.5.9:27017/wekan
CORS=*
BROWSER_POLICY_ENABLED=false
DEBUG=true
MAIL_URL=smtp://user:pass@mail.example.com:25
DISABLE_REGISTRATION=false
"""
    good = """
ROOT_URL=https://boards.example.com
MONGO_URL=mongodb://wekan_app:Q9mP4vL8xR2nK6wT1zB5cH3@10.0.5.9:27017/wekan?tls=true&authSource=admin
CORS=https://boards.example.com
BROWSER_POLICY_ENABLED=true
WITH_API=false
DEBUG=false
MAIL_URL=smtps://mailer:S8vK2pQ9xM4rL7@mail.example.com:465
DISABLE_REGISTRATION=true
"""
    rb = audit_wekan(parse_env_text(bad))
    rg = audit_wekan(parse_env_text(good))
    assert rb["finding_count"] >= 7 and rb["score"] == 0, rb
    assert rg["finding_count"] == 0 and rg["score"] == 100, rg
    print(f"P06 WEKAN SELF-TEST PASS: bad={rb['finding_count']} good={rg['score']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    elif args.file:
        res = audit_wekan(parse_env_text(Path(args.file).read_text(encoding="utf-8")))
        print(json.dumps(res, indent=2))
        sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)
    else:
        ap.print_help()
