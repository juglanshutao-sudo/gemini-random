#!/usr/bin/env python3
"""SABnzbd sabnzbd.ini Offline Security Configuration Auditor (Zero-Dependency CLI)."""
import argparse, json, re, sys

LOOPBACK = {"127.0.0.1", "localhost", "::1"}

def parse_sab_ini(text: str):
    sections = {}
    cur = "DEFAULT"
    sections[cur] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            cur = line.strip("[]").strip()
            sections.setdefault(cur, {})
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] in ('"', "'"):
                q = v[0]
                end = v.find(q, 1)
                v = v[1:end] if end != -1 else v[1:]
            else:
                v = re.split(r"\s+[#;]", v, maxsplit=1)[0].strip()
            sections.setdefault(cur, {})[k.strip().lower()] = v
    return sections

def audit_sabnzbd(text: str):
    cfg = parse_sab_ini(text)
    misc = cfg.get("misc", {})
    findings = []
    def add(rid, sev, key, msg, fix):
        findings.append({"id": rid, "severity": sev, "key": key, "message": msg, "remediation": fix})

    host = misc.get("host", "127.0.0.1").strip().strip("[]").lower()
    if host not in LOOPBACK:
        add("SAB-001", "HIGH", "misc.host", f"Web UI binds to non-loopback address ({host}).",
            "Bind misc.host to 127.0.0.1 or ::1 behind a TLS reverse proxy.")

    if misc.get("enable_https", "0") not in ("1", "true", "True"):
        add("SAB-002", "HIGH", "misc.enable_https", "HTTPS is disabled on the SABnzbd web interface.",
            "Set enable_https = 1 and configure valid https_cert and https_key.")

    user = misc.get("username", "").strip()
    pwd = misc.get("password", "").strip()
    if not user or not pwd:
        add("SAB-003", "CRITICAL", "misc.username/password", "Web UI authentication is missing or empty.",
            "Configure both username and a strong password (>=12 chars) under [misc].")
    elif len(pwd) < 12 or pwd.lower() in {"admin", "password", "sabnzbd", "123456"}:
        add("SAB-004", "HIGH", "misc.password", "Web UI password is weak or too short.",
            "Use a unique password of at least 12 characters.")

    api_key = misc.get("api_key", "").strip()
    if not api_key or len(api_key) < 24:
        add("SAB-005", "HIGH", "misc.api_key", "API key is missing or shorter than 24 characters.",
            "Regenerate a 32-char cryptographic api_key in SABnzbd Config > General.")

    wl = misc.get("host_whitelist", "").strip()
    if not wl or "*" in wl:
        add("SAB-006", "HIGH", "misc.host_whitelist", "host_whitelist is empty or wildcarded (DNS rebinding risk).",
            "Restrict host_whitelist to explicit trusted hostnames (e.g., sab.internal.example).")

    try:
        inet_exp = int(misc.get("inet_exposure", "0"))
    except ValueError:
        inet_exp = 5
    if inet_exp >= 4:
        add("SAB-007", "CRITICAL", "misc.inet_exposure", f"inet_exposure={inet_exp} exposes full Web UI/API externally.",
            "Set inet_exposure = 0 (local only) or 1 (API only) and use VPN/reverse proxy.")

    if misc.get("disable_api_key", "0") in ("1", "true", "True"):
        add("SAB-008", "CRITICAL", "misc.disable_api_key", "API key verification is disabled.",
            "Set disable_api_key = 0 immediately.")

    if misc.get("html_login", "1") in ("0", "false", "False"):
        add("SAB-009", "MEDIUM", "misc.html_login", "Basic HTTP auth fallback enabled instead of HTML form login.",
            "Set html_login = 1 for safer session handling over HTTPS.")

    perms = misc.get("permissions", "").strip()
    if perms in ("777", "0777", "666", "0666"):
        add("SAB-010", "MEDIUM", "misc.permissions", f"Overly permissive downloaded file mode ({perms}).",
            "Use 750 or 640 so downloaded files are not world-writable.")

    # Check Usenet servers SSL
    for sec, kv in cfg.items():
        if sec.startswith("servers") or ("host" in kv and "port" in kv and sec != "misc"):
            if kv.get("ssl", "0") not in ("1", "true", "True"):
                add("SAB-011", "HIGH", f"{sec}.ssl", f"Usenet server [{sec}] has TLS/SSL disabled.",
                    "Enable ssl = 1 and ssl_verify = 2 on all Usenet server blocks.")
            elif kv.get("ssl_verify", "2") == "0":
                add("SAB-012", "HIGH", f"{sec}.ssl_verify", f"Usenet server [{sec}] disables TLS certificate verification.",
                    "Set ssl_verify = 2 (strict) to prevent MITM attacks.")

    sev_w = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(sev_w.get(f["severity"], 5) for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}

VULN_SAMPLE = """
[misc]
host = 0.0.0.0
enable_https = 0
username =
password =
api_key = short
host_whitelist = *
inet_exposure = 4
disable_api_key = 1
permissions = 777

[servers]
[[news.example.net]]
host = news.example.net
port = 119
ssl = 0
ssl_verify = 0
"""

HARDENED_SAMPLE = """
[misc]
host = 127.0.0.1
enable_https = 1
username = sabadmin
password = Str0ng!Usenet#Pass2027
api_key = a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6
host_whitelist = sab.home.arpa
inet_exposure = 0
disable_api_key = 0
html_login = 1
permissions = 750

[[news.example.net]]
host = news.example.net
port = 563
ssl = 1
ssl_verify = 2
"""

def self_test():
    r_vuln = audit_sabnzbd(VULN_SAMPLE)
    ids = {f["id"] for f in r_vuln["findings"]}
    expected = {"SAB-001","SAB-002","SAB-003","SAB-005","SAB-006","SAB-007","SAB-008","SAB-010","SAB-011"}
    assert expected.issubset(ids), f"Missing expected IDs: {expected - ids}"
    r_hard = audit_sabnzbd(HARDENED_SAMPLE)
    assert r_hard["findings_count"] == 0 and r_hard["score"] == 100, f"Unexpected hardened findings: {r_hard}"
    print(f"P05 SABnzbd SELF-TEST PASS: vuln_findings={r_vuln['findings_count']} (score={r_vuln['score']}), hardened_score={r_hard['score']}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="SABnzbd sabnzbd.ini Security Auditor")
    ap.add_argument("--file", help="Path to sabnzbd.ini")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    args = ap.parse_args()
    if args.self_test or not args.file:
        self_test()
    else:
        res = audit_sabnzbd(open(args.file, encoding="utf-8").read())
        print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else f"Score: {res['score']}/100 ({res['findings_count']} findings)")
