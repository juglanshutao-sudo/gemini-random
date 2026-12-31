#!/usr/bin/env python3
"""
P05: Misskey Fediverse Node default.yml Security Configuration Auditor
Audits Misskey .config/default.yml for common self-hosted security misconfigurations:
- MK-01 (CRITICAL): Non-HTTPS public url (http://) or missing url
- MK-02 (CRITICAL): Weak/default database password or missing db.pass
- MK-03 (HIGH): Redis password missing or weak (<12 chars)
- MK-04 (HIGH): SSRF risk — allowedPrivateNetworks overlaps private/loopback/link-local/metadata CIDRs
- MK-05 (MEDIUM): signToActivityPubGet disabled (Authorized Fetch / Secure Mode rejection)
- MK-06 (MEDIUM): proxyRemoteFiles disabled (direct client fetches leak user IPs)
- MK-07 (MEDIUM): Excessive maxFileSize (> 500MB, disk-exhaustion DoS risk)
- MK-08 (HIGH): Plaintext credentials embedded in outgoing proxy URL (http/https/socks5)
"""
import argparse
import ipaddress
import json
import sys
from urllib.parse import urlparse

try:
    import yaml
except ImportError:
    yaml = None

WEAK_PASSWORDS = {"", "misskey", "password", "changeme", "example", "secret", "123456", "postgres", "admin", "example-misskey-pass"}
SENSITIVE_NETS = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


def _strip_inline_comment(line: str) -> str:
    in_quote = None
    for idx, ch in enumerate(line):
        if ch in ("'", '"') and (idx == 0 or line[idx - 1] != "\\"):
            if in_quote is None:
                in_quote = ch
            elif in_quote == ch:
                in_quote = None
        elif ch == "#" and in_quote is None:
            return line[:idx]
    return line


def parse_yaml_safe(text: str):
    if yaml is not None:
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            return None, f"YAML parse error: {exc}"
        return (data if isinstance(data, dict) else {}), None
    # Minimal quote-aware fallback parser
    out = {}
    cur_section = None
    for raw in text.splitlines():
        line = _strip_inline_comment(raw).rstrip()
        if not line.strip():
            continue
        if not line.startswith(" ") and ":" in line:
            k, v = line.split(":", 1)
            k, v = k.strip(), v.strip().strip("'\"")
            if v == "":
                out[k] = {}
                cur_section = k
            else:
                out[k] = v
                cur_section = None
        elif cur_section and ":" in line:
            k, v = line.strip().split(":", 1)
            out[cur_section][k.strip()] = v.strip().strip("'\"")
    return out, None


def audit_misskey_config(text: str) -> dict:
    cfg, err = parse_yaml_safe(text)
    if err is not None:
        return {
            "score": 0,
            "finding_count": 1,
            "findings": [{"id": "MK-PARSE", "severity": "CRITICAL", "key": "yaml", "message": err}],
        }
    findings = []

    url = str(cfg.get("url", "") or "").strip()
    if not url or not url.lower().startswith("https://"):
        findings.append({
            "id": "MK-01", "severity": "CRITICAL", "key": "url",
            "message": f"Misskey public url must use HTTPS (got '{url or 'missing'}'); ActivityPub federation & HTTP Signatures require TLS."
        })

    db = cfg.get("db") if isinstance(cfg.get("db"), dict) else {}
    db_pass = str(db.get("pass", "") or "").strip()
    if db_pass.lower() in WEAK_PASSWORDS or len(db_pass) < 12:
        findings.append({
            "id": "MK-02", "severity": "CRITICAL", "key": "db.pass",
            "message": "PostgreSQL password (db.pass) is missing, default/weak, or shorter than 12 characters."
        })

    redis = cfg.get("redis") if isinstance(cfg.get("redis"), dict) else {}
    redis_pass = str(redis.get("pass", "") or "").strip()
    if not redis_pass or redis_pass.lower() in WEAK_PASSWORDS or len(redis_pass) < 12:
        findings.append({
            "id": "MK-03", "severity": "HIGH", "key": "redis.pass",
            "message": "Redis authentication (redis.pass) is missing or weak (<12 chars), exposing job queues and session cache."
        })

    allowed_priv = cfg.get("allowedPrivateNetworks")
    if isinstance(allowed_priv, list):
        risky_cidrs = []
        for cidr in allowed_priv:
            s = str(cidr).strip()
            try:
                net = ipaddress.ip_network(s, strict=False)
                if any(net.version == sn.version and net.overlaps(sn) for sn in SENSITIVE_NETS):
                    risky_cidrs.append(s)
            except ValueError:
                if s in ("0.0.0.0/0", "::/0"):
                    risky_cidrs.append(s)
        if risky_cidrs:
            findings.append({
                "id": "MK-04", "severity": "HIGH", "key": "allowedPrivateNetworks",
                "message": f"CIDR(s) {risky_cidrs} in allowedPrivateNetworks overlap private/loopback/link-local/metadata ranges (SSRF risk)."
            })

    if cfg.get("signToActivityPubGet") is False:
        findings.append({
            "id": "MK-05", "severity": "MEDIUM", "key": "signToActivityPubGet",
            "message": "signToActivityPubGet is disabled; Authorized Fetch (Secure Mode) instances will reject unsigned GET requests."
        })

    proxy_media = cfg.get("proxyRemoteFiles")
    if proxy_media is False:
        findings.append({
            "id": "MK-06", "severity": "MEDIUM", "key": "proxyRemoteFiles",
            "message": "proxyRemoteFiles is false; client browsers fetch remote Fediverse media directly, leaking user IPs to remote servers."
        })

    max_file = cfg.get("maxFileSize")
    if isinstance(max_file, (int, float)) and max_file > 524288000:
        findings.append({
            "id": "MK-07", "severity": "MEDIUM", "key": "maxFileSize",
            "message": f"maxFileSize ({max_file} bytes) exceeds 500MB, increasing disk-exhaustion DoS risk."
        })

    proxy_val = cfg.get("proxy")
    if isinstance(proxy_val, str) and proxy_val.strip():
        parsed_proxy = urlparse(proxy_val.strip())
        if parsed_proxy.scheme.lower() in ("http", "https", "socks5", "socks5h") and (parsed_proxy.username or parsed_proxy.password):
            findings.append({
                "id": "MK-08", "severity": "HIGH", "key": "proxy",
                "message": f"Plaintext credentials embedded in {parsed_proxy.scheme.upper()} proxy URL inside default.yml."
            })

    score = max(0, 100 - sum(30 if f["severity"] == "CRITICAL" else 18 if f["severity"] == "HIGH" else 10 for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


INSECURE_SAMPLE = """
url: http://misskey.local/
port: 3000
db:
  host: localhost
  port: 5432
  db: misskey
  user: misskey
  pass: example-misskey-pass
redis:
  host: localhost
  port: 6379
allowedPrivateNetworks:
  - 192.168.1.0/24
  - 169.254.169.254/32
signToActivityPubGet: false
proxyRemoteFiles: false
maxFileSize: 1073741824
proxy: socks5://admin:hunter2@10.0.0.2:1080
"""

HARDENED_SAMPLE = """
url: https://social.example.org/
port: 3000
db:
  host: 127.0.0.1
  port: 5432
  db: misskey
  user: misskey_prod
  pass: "K9v$2pL8#qR4!mX7zW3n"
redis:
  host: 127.0.0.1
  port: 6379
  pass: "R7t!9cF2@hJ5$wN8vB4k"
# proxy: http://commented:secret@10.0.0.2:8080
signToActivityPubGet: true
proxyRemoteFiles: true
maxFileSize: 262144000
"""


def run_self_test():
    bad = audit_misskey_config(INSECURE_SAMPLE)
    good = audit_misskey_config(HARDENED_SAMPLE)
    malformed = audit_misskey_config("url: [unclosed")
    bad_ids = {f["id"] for f in bad["findings"]}
    expected = {"MK-01", "MK-02", "MK-03", "MK-04", "MK-05", "MK-06", "MK-07", "MK-08"}
    assert bad_ids == expected, f"Expected {expected}, got {bad_ids}"
    assert good["finding_count"] == 0 and good["score"] == 100, f"Hardened false positive: {good}"
    assert malformed["findings"][0]["id"] == "MK-PARSE", f"Expected YAML error handling: {malformed}"
    print(f"MISSKEY AUDITOR SELF-TEST PASS: insecure_findings={bad['finding_count']} (score={bad['score']}), hardened_findings={good['finding_count']} (score={good['score']})")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Misskey default.yml Security Auditor")
    p.add_argument("file", nargs="?", help="Path to default.yml")
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    if args.self_test:
        run_self_test()
    elif args.file:
        with open(args.file, "r", encoding="utf-8") as fh:
            res = audit_misskey_config(fh.read())
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        p.print_help()
        sys.exit(1)
