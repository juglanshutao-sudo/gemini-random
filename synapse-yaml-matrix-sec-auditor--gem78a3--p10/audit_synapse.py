#!/usr/bin/env python3
"""
P10: Matrix Synapse homeserver.yaml Security Configuration Auditor
Audits self-hosted Matrix Synapse homeserver.yaml for production security risks:
- SY-01 (CRITICAL): enable_registration: true without registration_requires_token: true or enable_registration_captcha: true
- SY-02 (CRITICAL): Missing or weak (<24 chars) registration_shared_secret, macaroon_secret_key, or form_secret
- SY-03 (HIGH): Non-HTTPS public_baseurl (http://) or missing public_baseurl
- SY-04 (HIGH): Listeners binding 0.0.0.0/:: with tls: false
- SY-05 (HIGH): Weak PostgreSQL password (<12 chars) or sqlite3 used in production
- SY-06 (MEDIUM): federation_verify_certificates: false (MITM risk on S2S federation)
- SY-07 (MEDIUM): url_preview_enabled: true without blocking BOTH loopback (127.0.0.0/8) and link-local/metadata (169.254.0.0/16)
"""
import argparse
import json
import sys

try:
    import yaml
except ImportError:
    yaml = None

WEAK_SECRETS = {"", "changeme", "secret", "synapse", "password", "replace_me", "test"}


def audit_synapse_config(text: str) -> dict:
    if yaml is not None:
        try:
            cfg = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            return {
                "score": 0,
                "finding_count": 1,
                "findings": [{"id": "SY-PARSE", "severity": "CRITICAL", "key": "yaml", "message": f"YAML parse error: {exc}"}],
            }
    else:
        cfg = {}
    if not isinstance(cfg, dict):
        cfg = {}
    findings = []

    if cfg.get("enable_registration") is True:
        if cfg.get("registration_requires_token") is not True and cfg.get("enable_registration_captcha") is not True:
            findings.append({
                "id": "SY-01", "severity": "CRITICAL", "key": "enable_registration",
                "message": "Open registration enabled without registration_requires_token: true or enable_registration_captcha: true."
            })

    weak_or_missing_secrets = []
    for skey in ("registration_shared_secret", "macaroon_secret_key", "form_secret"):
        val = str(cfg.get(skey, "") or "").strip()
        if skey not in cfg or val.lower() in WEAK_SECRETS or len(val) < 24:
            weak_or_missing_secrets.append(skey)
    if weak_or_missing_secrets:
        findings.append({
            "id": "SY-02", "severity": "CRITICAL", "key": ",".join(weak_or_missing_secrets),
            "message": f"Secret(s) {weak_or_missing_secrets} are missing, weak, or shorter than 24 characters."
        })

    baseurl = str(cfg.get("public_baseurl", "") or "").strip()
    if not baseurl or not baseurl.lower().startswith("https://"):
        findings.append({
            "id": "SY-03", "severity": "HIGH", "key": "public_baseurl",
            "message": f"public_baseurl must use HTTPS (got '{baseurl or 'missing'}')."
        })

    listeners = cfg.get("listeners") if isinstance(cfg.get("listeners"), list) else []
    for lst in listeners:
        if not isinstance(lst, dict):
            continue
        binds = lst.get("bind_addresses") or []
        if ("0.0.0.0" in binds or "::" in binds) and lst.get("tls") is False:
            findings.append({
                "id": "SY-04", "severity": "HIGH", "key": "listeners.bind_addresses",
                "message": f"Listener on port {lst.get('port')} binds all interfaces (0.0.0.0/::) without TLS; bind 127.0.0.1 behind a TLS reverse proxy."
            })
            break

    db = cfg.get("database") if isinstance(cfg.get("database"), dict) else {}
    db_args = db.get("args") if isinstance(db.get("args"), dict) else {}
    if db.get("name") == "sqlite3":
        findings.append({
            "id": "SY-05", "severity": "HIGH", "key": "database.name",
            "message": "SQLite (sqlite3) is configured; production Matrix Synapse deployments should use PostgreSQL (psycopg2)."
        })
    elif db.get("name") == "psycopg2":
        pw = str(db_args.get("password", "") or "").strip()
        if pw.lower() in WEAK_SECRETS or len(pw) < 12:
            findings.append({
                "id": "SY-05", "severity": "HIGH", "key": "database.args.password",
                "message": "PostgreSQL password in database.args.password is missing or weak (<12 chars)."
            })

    if cfg.get("federation_verify_certificates") is False:
        findings.append({
            "id": "SY-06", "severity": "MEDIUM", "key": "federation_verify_certificates",
            "message": "federation_verify_certificates is disabled, exposing server-to-server federation to TLS MITM attacks."
        })

    if cfg.get("url_preview_enabled") is True:
        bl = [str(x).strip() for x in (cfg.get("url_preview_ip_range_blacklist") or [])]
        has_loopback = any("127.0.0.0/8" in x for x in bl)
        has_linklocal = any("169.254.0.0/16" in x for x in bl)
        if not (has_loopback and has_linklocal):
            findings.append({
                "id": "SY-07", "severity": "MEDIUM", "key": "url_preview_ip_range_blacklist",
                "message": "url_preview_enabled is true without blocking BOTH loopback (127.0.0.0/8) and link-local/metadata (169.254.0.0/16) CIDRs."
            })

    score = max(0, 100 - sum(30 if f["severity"] == "CRITICAL" else 18 if f["severity"] == "HIGH" else 10 for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


INSECURE_SAMPLE = """
server_name: matrix.example.org
public_baseurl: http://matrix.example.org/
enable_registration: true
registration_shared_secret: changeme
federation_verify_certificates: false
url_preview_enabled: true
url_preview_ip_range_blacklist:
  - '127.0.0.0/8'
listeners:
  - port: 8008
    tls: false
    type: http
    bind_addresses: ['0.0.0.0']
database:
  name: psycopg2
  args:
    user: synapse
    password: password
"""

HARDENED_SAMPLE = """
server_name: matrix.example.org
public_baseurl: https://matrix.example.org/
enable_registration: true
registration_requires_token: true
registration_shared_secret: "K9v$2pL8#qR4!mX7zW3nT6yU1bV5cD0e"
macaroon_secret_key: "M3p@8qW2#rT5$yU9!iO1aS4dF6gH7jK0"
form_secret: "F7z!4xC9@vB2#nM5$kL8pQ1wE3rT6yU2"
federation_verify_certificates: true
url_preview_enabled: true
url_preview_ip_range_blacklist:
  - '127.0.0.0/8'
  - '10.0.0.0/8'
  - '169.254.0.0/16'
  - '192.168.0.0/16'
listeners:
  - port: 8008
    tls: false
    type: http
    x_forwarded: true
    bind_addresses: ['127.0.0.1']
database:
  name: psycopg2
  args:
    user: synapse_prod
    password: "R7t!9cF2@hJ5$wN8vB4k"
"""


def run_self_test():
    bad = audit_synapse_config(INSECURE_SAMPLE)
    good = audit_synapse_config(HARDENED_SAMPLE)
    sqlite_res = audit_synapse_config(HARDENED_SAMPLE.replace("name: psycopg2", "name: sqlite3"))
    malformed = audit_synapse_config("listeners: [unclosed")
    bad_ids = {f["id"] for f in bad["findings"]}
    expected = {"SY-01", "SY-02", "SY-03", "SY-04", "SY-05", "SY-06", "SY-07"}
    assert bad_ids == expected, f"Expected {expected}, got {bad_ids}"
    assert good["finding_count"] == 0 and good["score"] == 100, f"Hardened false positive: {good}"
    assert any(f["id"] == "SY-05" for f in sqlite_res["findings"])
    assert malformed["findings"][0]["id"] == "SY-PARSE"
    print(f"SYNAPSE AUDITOR SELF-TEST PASS: insecure_findings={bad['finding_count']} (score={bad['score']}), hardened_findings={good['finding_count']} (score={good['score']})")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Matrix Synapse homeserver.yaml Security Auditor")
    p.add_argument("file", nargs="?", help="Path to homeserver.yaml")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        run_self_test()
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as fh:
            print(json.dumps(audit_synapse_config(fh.read()), ensure_ascii=False, indent=2))
    else:
        p.print_help()
        sys.exit(1)
