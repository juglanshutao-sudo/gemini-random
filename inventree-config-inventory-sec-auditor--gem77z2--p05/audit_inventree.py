#!/usr/bin/env python3
"""InvenTree config.yaml / .env Security & Deployment Auditor (Batch 77 P05)."""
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


def parse_inventree_config(text: str) -> dict:
    # Supports both .env (INVENTREE_*) and flat/1-level YAML (config.yaml)
    if "=" in text and any(l.strip().startswith(("INVENTREE_", "export INVENTREE_")) for l in text.splitlines()):
        return parse_env_text(text)
    cfg = {}
    section = ""
    list_key = ""
    for raw in text.splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" \t"))
        line = raw.strip()
        if line.startswith("- ") and list_key:
            item = line[2:].strip()
            if item.startswith(("'", '"')) and len(item) >= 2 and item[0] == item[-1]:
                item = item[1:-1]
            cfg[list_key] = f"{cfg[list_key]},{item}" if cfg.get(list_key) else item
            continue
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip().upper()
        v = v.strip()
        if v.startswith(("'", '"')) and len(v) >= 2 and v[0] == v[-1]:
            v = v[1:-1]
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        if indent == 0 and v == "":
            section = k
            list_key = f"INVENTREE_{k}"
            continue
        list_key = ""
        key = f"INVENTREE_{section}_{k}" if (indent > 0 and section) else f"INVENTREE_{k}"
        cfg[key] = v
    return cfg

def audit_inventree(cfg: dict) -> dict:
    findings = []
    def add(rid, sev, title, detail, fix):
        findings.append({"id": rid, "severity": sev, "title": title, "detail": detail, "remediation": fix})

    debug = cfg.get("INVENTREE_DEBUG", "false").lower()
    if debug in ("true", "1", "yes", "on"):
        add("INV-01", "CRITICAL", "Django DEBUG mode enabled",
            f"INVENTREE_DEBUG={debug} exposes stack traces and internal settings.",
            "Set INVENTREE_DEBUG=False in production.")

    sk = cfg.get("INVENTREE_SECRET_KEY", "")
    if is_weak_secret(sk, 32):
        add("INV-02", "CRITICAL", "Missing or weak INVENTREE_SECRET_KEY",
            f"Secret key length={len(sk)} fails cryptographic entropy threshold (>=32 chars).",
            "Generate a random 50+ char secret key and store via secret_key_file or env secret.")

    hosts = cfg.get("INVENTREE_ALLOWED_HOSTS", "").strip()
    if not hosts or "*" in [h.strip() for h in hosts.split(",")]:
        add("INV-03", "HIGH", "Wildcard or empty INVENTREE_ALLOWED_HOSTS",
            f"INVENTREE_ALLOWED_HOSTS='{hosts}' enables HTTP Host header poisoning.",
            "Restrict INVENTREE_ALLOWED_HOSTS to explicit production FQDNs.")

    cors_all = cfg.get("INVENTREE_CORS_ORIGIN_ALLOW_ALL", "false").lower()
    if cors_all in ("true", "1", "yes"):
        add("INV-04", "HIGH", "Unrestricted CORS origin policy",
            "INVENTREE_CORS_ORIGIN_ALLOW_ALL=True allows any origin to query authenticated APIs.",
            "Set INVENTREE_CORS_ORIGIN_ALLOW_ALL=False and whitelist INVENTREE_CORS_ORIGIN_WHITELIST.")

    site_url = cfg.get("INVENTREE_SITE_URL", "").strip()
    if site_url:
        u = urlparse(site_url)
        if u.scheme != "https" and not is_loopback_host(u.hostname or ""):
            add("INV-05", "HIGH", "Non-HTTPS INVENTREE_SITE_URL",
                f"INVENTREE_SITE_URL='{site_url}' transmits sessions and barcode/API tokens over HTTP.",
                "Serve InvenTree behind TLS and set INVENTREE_SITE_URL=https://...")

    cookie_sec = cfg.get("INVENTREE_COOKIE_SECURE", "").lower()
    if cookie_sec in ("false", "0", "no"):
        add("INV-06", "MEDIUM", "Insecure session cookies",
            "INVENTREE_COOKIE_SECURE is disabled.",
            "Set INVENTREE_COOKIE_SECURE=True when running over HTTPS.")

    db_engine = cfg.get("INVENTREE_DB_ENGINE", cfg.get("INVENTREE_DATABASE_ENGINE", "")).lower()
    db_host = cfg.get("INVENTREE_DB_HOST", cfg.get("INVENTREE_DATABASE_HOST", ""))
    db_pw = cfg.get("INVENTREE_DB_PASSWORD", cfg.get("INVENTREE_DATABASE_PASSWORD", ""))
    db_ssl = cfg.get("INVENTREE_DB_SSLMODE", cfg.get("INVENTREE_DATABASE_SSLMODE", "")).lower()
    if "sqlite" in db_engine:
        add("INV-07", "MEDIUM", "SQLite configured for inventory database",
            "SQLite lacks multi-worker concurrency locking for production InvenTree deployments.",
            "Migrate to PostgreSQL (django.db.backends.postgresql).")
    else:
        if db_host and is_weak_secret(db_pw, 14):
            add("INV-08", "HIGH", "Weak or default database password",
                "INVENTREE_DB_PASSWORD is too short or uses a placeholder token.",
                "Rotate database credentials to >=20 random characters.")
        if db_host and not is_loopback_host(db_host) and db_ssl not in ("require", "verify-ca", "verify-full"):
            add("INV-09", "HIGH", "Remote database connection lacks enforced TLS",
                f"Remote DB host '{db_host}' has sslmode='{db_ssl or 'unset'}'.",
                "Set sslmode=require or verify-full for remote database hosts.")

    plugins = cfg.get("INVENTREE_PLUGINS_ENABLED", "false").lower()
    plugin_install = cfg.get("INVENTREE_PLUGIN_NOINSTALL", "").lower()
    if plugins in ("true", "1", "yes", "on") and plugin_install in ("", "false", "0", "no", "off"):
        add("INV-10", "LOW", "Dynamic plugin installation enabled",
            "INVENTREE_PLUGINS_ENABLED=True without pinning/disabling runtime pip installs increases supply-chain risk.",
            "Pin plugin versions and review third-party InvenTree plugins before enabling.")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"tool": "inventree-config-inventory-sec-auditor", "score": score, "finding_count": len(findings), "findings": findings}

def self_test():
    bad = """
INVENTREE_DEBUG=True
INVENTREE_SECRET_KEY=changeme123
INVENTREE_ALLOWED_HOSTS=*
INVENTREE_CORS_ORIGIN_ALLOW_ALL=True
INVENTREE_SITE_URL=http://inv.example.com
INVENTREE_COOKIE_SECURE=False
INVENTREE_DB_ENGINE=postgresql
INVENTREE_DB_HOST=10.20.30.40
INVENTREE_DB_PASSWORD=inventree
"""
    good = """
INVENTREE_DEBUG=False
INVENTREE_SECRET_KEY=k9#Xm2$vQ8!pL5@nR3^wZ7&cB4*fT1(yH6)jD0_eS9+uA2
INVENTREE_ALLOWED_HOSTS=inv.corp.example.com
INVENTREE_CORS_ORIGIN_ALLOW_ALL=False
INVENTREE_SITE_URL=https://inv.corp.example.com
INVENTREE_COOKIE_SECURE=True
INVENTREE_DB_ENGINE=postgresql
INVENTREE_DB_HOST=10.20.30.40
INVENTREE_DB_PASSWORD=Zp8#vN3!qK9@rM5^xL2$tW7&
INVENTREE_DB_SSLMODE=verify-full
INVENTREE_PLUGINS_ENABLED=False
"""
    yaml_bad = """
debug: true
secret_key: secret
allowed_hosts: "*"
site_url: "http://inv.corp.local"
database:
  engine: sqlite3
"""
    r_bad = audit_inventree(parse_inventree_config(bad))
    r_good = audit_inventree(parse_inventree_config(good))
    r_yaml = audit_inventree(parse_inventree_config(yaml_bad))
    assert r_bad["finding_count"] >= 7 and r_bad["score"] == 0, r_bad
    assert r_good["finding_count"] == 0 and r_good["score"] == 100, r_good
    assert r_yaml["finding_count"] >= 5 and any(f["id"] == "INV-07" for f in r_yaml["findings"]), r_yaml
    print(f"P05 INVENTREE SELF-TEST PASS: bad={r_bad['finding_count']} good={r_good['score']} yaml={r_yaml['finding_count']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    elif args.file:
        res = audit_inventree(parse_inventree_config(Path(args.file).read_text(encoding="utf-8")))
        print(json.dumps(res, indent=2))
        sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)
    else:
        ap.print_help()
