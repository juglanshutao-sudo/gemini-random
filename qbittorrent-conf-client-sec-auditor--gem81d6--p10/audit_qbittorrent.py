#!/usr/bin/env python3
"""Offline security auditor for qBittorrent.conf (Qt INI WebUI security settings)."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
from typing import Dict, List, Any

SEVERITY_WEIGHT = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 4}

def parse_qbt_conf(text: str) -> Dict[str, Dict[str, str]]:
    sections: Dict[str, Dict[str, str]] = {"__root__": {}}
    cur = "__root__"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        m = re.match(r"^\[([^\]]+)\]$", line)
        if m:
            cur = m.group(1).strip().lower()
            sections.setdefault(cur, {})
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            val = v.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                val = val[1:-1]
            elif " #" in val:
                val = val.split(" #", 1)[0].strip()
            sections[cur][k.strip().lower()] = val
    return sections

def _is_true(val: str | None, default: bool = False) -> bool:
    if val is None: return default
    low = val.strip().lower()
    if low in ("true", "1", "yes", "on"): return True
    if low in ("false", "0", "no", "off"): return False
    return default

def audit_qbittorrent_conf(text: str) -> Dict[str, Any]:
    conf = parse_qbt_conf(text)
    prefs = conf.get("preferences", {})
    total_keys = sum(len(v) for v in conf.values())
    if total_keys == 0:
        return {"score": 100, "grade": "A", "finding_count": 0, "findings": [], "parsed_keys": 0}

    findings: List[Dict[str, str]] = []
    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    webui_on = _is_true(prefs.get("webui\\enabled"), True)
    if not webui_on:
        return {"score": 100, "grade": "A", "finding_count": 0, "findings": [], "parsed_keys": total_keys}

    addr = prefs.get("webui\\address", "*").strip()
    https_on = _is_true(prefs.get("webui\\https\\enabled"), False)
    if addr in ("*", "0.0.0.0", "::", "") and not https_on:
        add("QBT-001", "CRITICAL", "WebUI\\HTTPS\\Enabled",
            f"WebUI listens on '{addr or '*'}' without HTTPS enabled; credentials and API cookies travel in plaintext.",
            "Bind `WebUI\\Address=127.0.0.1` behind a TLS reverse proxy, or set `WebUI\\HTTPS\\Enabled=true`.")

    # LocalHostAuth bypassed
    if "webui\\localhostauth" in prefs and not _is_true(prefs.get("webui\\localhostauth"), True):
        add("QBT-002", "HIGH", "WebUI\\LocalHostAuth",
            "Localhost authentication bypass (`WebUI\\LocalHostAuth=false`) allows SSRF or local processes full RCE via torrent-completion commands.",
            "Set `WebUI\\LocalHostAuth=true`.")

    # AuthSubnetWhitelist wildcard
    wl_on = _is_true(prefs.get("webui\\authsubnetwhitelistenabled"), False)
    wl_val = prefs.get("webui\\authsubnetwhitelist", "")
    if wl_on:
        nets = [n.strip() for n in re.split(r"[,\s]+", wl_val) if n.strip()]
        if any(n in ("0.0.0.0/0", "::/0", "*") for n in nets):
            add("QBT-003", "CRITICAL", "WebUI\\AuthSubnetWhitelist",
                "AuthSubnetWhitelist contains wildcard CIDR (`0.0.0.0/0` or `::/0`), disabling WebUI authentication globally.",
                "Disable `WebUI\\AuthSubnetWhitelistEnabled=false` or restrict to trusted management IPs.")

    # CSRFProtection disabled
    if "webui\\csrfprotection" in prefs and not _is_true(prefs.get("webui\\csrfprotection"), True):
        add("QBT-004", "HIGH", "WebUI\\CSRFProtection",
            "WebUI CSRF protection is disabled, allowing malicious websites to modify download paths or execute autorun commands.",
            "Set `WebUI\\CSRFProtection=true`.")

    # ClickjackingProtection disabled
    if "webui\\clickjackingprotection" in prefs and not _is_true(prefs.get("webui\\clickjackingprotection"), True):
        add("QBT-005", "MEDIUM", "WebUI\\ClickjackingProtection",
            "WebUI clickjacking protection (`X-Frame-Options`) is disabled.",
            "Set `WebUI\\ClickjackingProtection=true`.")

    # HostHeaderValidation disabled
    if "webui\\hostheadervalidation" in prefs and not _is_true(prefs.get("webui\\hostheadervalidation"), True):
        add("QBT-006", "HIGH", "WebUI\\HostHeaderValidation",
            "Host header validation is disabled, exposing WebUI to DNS rebinding attacks.",
            "Set `WebUI\\HostHeaderValidation=true`.")

    # Password_PBKDF2 missing or legacy weak
    pw_pbkdf2 = prefs.get("webui\\password_pbkdf2", "")
    pw_ha1 = prefs.get("webui\\password_ha1", "")
    if pw_ha1 and not pw_pbkdf2:
        add("QBT-007", "HIGH", "WebUI\\Password_ha1",
            "Legacy MD5 HA1 password hash detected instead of PBKDF2-HMAC-SHA512.",
            "Reset the WebUI password in modern qBittorrent to generate `@ByteArray(...)` PBKDF2 hash.")
    elif not pw_pbkdf2 and not pw_ha1:
        add("QBT-007", "CRITICAL", "WebUI\\Password_PBKDF2",
            "No WebUI password hash configured in Preferences.",
            "Configure a strong WebUI password (`WebUI\\Password_PBKDF2`).")

    # Autorun command enabled while exposed
    autorun_on = _is_true(prefs.get("autorun\\enabled"), False) or _is_true(conf.get("autorun", {}).get("enabled"), False)
    if autorun_on and addr in ("*", "0.0.0.0", "::", ""):
        add("QBT-008", "HIGH", "AutoRun\\enabled",
            "External program execution on torrent completion is enabled while WebUI binds to all interfaces.",
            "Disable AutoRun or restrict WebUI to loopback/VPN.")

    penalty = sum(SEVERITY_WEIGHT[f["severity"]] for f in findings)
    score = max(0, 100 - penalty)
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 55 else "D" if score >= 35 else "F"
    return {
        "score": score, "grade": grade,
        "finding_count": len(findings), "findings": findings,
        "parsed_keys": total_keys,
    }

def run_self_tests() -> None:
    hardened = """
[Preferences]
WebUI\\Enabled=true
WebUI\\Address=127.0.0.1
WebUI\\HTTPS\\Enabled=true
WebUI\\LocalHostAuth=true
WebUI\\AuthSubnetWhitelistEnabled=false
WebUI\\CSRFProtection=true
WebUI\\ClickjackingProtection=true
WebUI\\HostHeaderValidation=true
WebUI\\Password_PBKDF2="@ByteArray(abc123:def456)"
"""
    r_ok = audit_qbittorrent_conf(hardened)
    assert r_ok["finding_count"] == 0 and r_ok["score"] == 100, r_ok

    insecure = """
[Preferences]
WebUI\\Enabled=true
WebUI\\Address=*
WebUI\\HTTPS\\Enabled=false
WebUI\\LocalHostAuth=false
WebUI\\AuthSubnetWhitelistEnabled=true
WebUI\\AuthSubnetWhitelist=0.0.0.0/0
WebUI\\CSRFProtection=false
WebUI\\ClickjackingProtection=false
WebUI\\HostHeaderValidation=false
WebUI\\Password_ha1="@ByteArray(deadbeef)"

[AutoRun]
enabled=true
"""
    r_bad = audit_qbittorrent_conf(insecure)
    ids = {f["id"] for f in r_bad["findings"]}
    expected = {f"QBT-00{i}" for i in range(1, 9)}
    assert ids == expected, f"Mismatch: {ids} vs {expected}"
    assert r_bad["grade"] == "F"
    assert audit_qbittorrent_conf("# empty\n")["finding_count"] == 0
    print(f"QBITTORRENT_AUDIT_PASS: hardened={r_ok['score']} insecure={r_bad['score']}({len(ids)} findings)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("conf", nargs="?")
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    if args.test or not args.conf:
        run_self_tests()
    else:
        print(json.dumps(audit_qbittorrent_conf(Path(args.conf).read_text(encoding="utf-8")), indent=2))
