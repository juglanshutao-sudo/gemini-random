#!/usr/bin/env python3
"""Deluge core.conf / web.conf Security Auditor (P07).
Parses Deluge's concatenated-JSON format ({meta}{config}) or standard JSON and audits daemon/web security.
"""
import argparse, json, sys
from typing import Any, Dict, List

def parse_deluge_conf(text: str) -> Dict[str, Any]:
    """Deluge .conf files consist of two concatenated JSON objects: header + config dict."""
    dec = json.JSONDecoder()
    s = text.strip()
    objs: List[Dict[str, Any]] = []
    idx = 0
    while idx < len(s):
        while idx < len(s) and s[idx].isspace():
            idx += 1
        if idx >= len(s):
            break
        obj, end = dec.raw_decode(s, idx)
        if isinstance(obj, dict):
            objs.append(obj)
        idx = end
    if not objs:
        return {}
    return objs[-1]

def audit_deluge(text: str) -> List[Dict[str, str]]:
    try:
        cfg = parse_deluge_conf(text)
    except json.JSONDecodeError as e:
        return [{"rule": "DELUGE-PARSE", "severity": "CRITICAL", "message": f"Invalid Deluge JSON syntax: {e}", "remediation": "Fix JSON syntax in core.conf/web.conf."}]
    findings: List[Dict[str, str]] = []

    # core.conf checks
    if cfg.get("allow_remote") is True:
        findings.append({
            "rule": "DELUGE-001", "severity": "HIGH",
            "message": "core.conf sets allow_remote: true, exposing the RPC daemon beyond localhost.",
            "remediation": "Set allow_remote: false or restrict access via SSH tunnel / WireGuard VPN."
        })
    if cfg.get("upnp") is True or cfg.get("natpmp") is True:
        findings.append({
            "rule": "DELUGE-002", "severity": "MEDIUM",
            "message": "UPnP/NAT-PMP automatic port forwarding is enabled (upnp/natpmp: true).",
            "remediation": "Disable upnp and natpmp and configure explicit firewall rules if needed."
        })
    if cfg.get("enc_in_policy") == 2 or cfg.get("enc_out_policy") == 2:
        findings.append({
            "rule": "DELUGE-003", "severity": "HIGH",
            "message": "Protocol encryption is disabled (enc_in_policy=2 or enc_out_policy=2).",
            "remediation": "Set enc_in_policy and enc_out_policy to 0 (Forced) or 1 (Enabled)."
        })
    if cfg.get("enc_level") == 0:
        findings.append({
            "rule": "DELUGE-004", "severity": "MEDIUM",
            "message": "enc_level is 0 (Handshake only), leaving peer payload traffic unencrypted.",
            "remediation": "Set enc_level to 1 (Full Stream)."
        })
    if cfg.get("enc_prefer_rc4") is True:
        findings.append({
            "rule": "DELUGE-005", "severity": "MEDIUM",
            "message": "enc_prefer_rc4 is true, preferring deprecated RC4 cipher.",
            "remediation": "Set enc_prefer_rc4: false."
        })

    # web.conf checks
    if "https" in cfg and cfg.get("https") is False:
        findings.append({
            "rule": "DELUGE-006", "severity": "HIGH",
            "message": "web.conf sets https: false, serving WebUI credentials over plaintext HTTP.",
            "remediation": "Enable https: true with valid cert/pkey or terminate TLS via a local reverse proxy."
        })
    iface = cfg.get("interface")
    if isinstance(iface, str) and iface.strip().strip("[]") in ("0.0.0.0", "", "::"):
        findings.append({
            "rule": "DELUGE-007", "severity": "HIGH",
            "message": f"web.conf binds WebUI to wildcard interface '{iface}'.",
            "remediation": "Bind interface to '127.0.0.1' behind an authenticated HTTPS reverse proxy."
        })
    if str(cfg.get("pwd_sha1", "")).strip().lower() == "2ce1a410bcdcc53064129b6d950f2e9fee4edc1e":
        findings.append({
            "rule": "DELUGE-008", "severity": "CRITICAL",
            "message": "web.conf still uses the default Deluge WebUI password ('deluge').",
            "remediation": "Change the WebUI password immediately."
        })
    st = cfg.get("session_timeout")
    if not isinstance(st, bool) and isinstance(st, (int, float)) and (st <= 0 or st > 86400):
        findings.append({
            "rule": "DELUGE-009", "severity": "LOW",
            "message": f"web.conf session_timeout ({st}s) exceeds 24h or never expires.",
            "remediation": "Set session_timeout between 900 and 3600 seconds."
        })

    return findings

def self_test() -> None:
    insecure_core = """{"file": 1, "format": 1}{
  "allow_remote": true,
  "upnp": true,
  "natpmp": false,
  "enc_in_policy": 2,
  "enc_out_policy": 1,
  "enc_level": 0,
  "enc_prefer_rc4": true
}"""
    insecure_web = """{"file": 2, "format": 1}{
  "https": false,
  "interface": "[::]",
  "pwd_sha1": "2CE1A410BCDCC53064129B6D950F2E9FEE4EDC1E",
  "session_timeout": 604800
}"""
    hardened_combined = """{"file": 1, "format": 1}{
  "allow_remote": false,
  "upnp": false,
  "natpmp": false,
  "enc_in_policy": 0,
  "enc_out_policy": 0,
  "enc_level": 1,
  "enc_prefer_rc4": false,
  "https": true,
  "interface": "127.0.0.1",
  "pwd_sha1": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b",
  "session_timeout": 3600
}"""
    f_core = audit_deluge(insecure_core)
    f_web = audit_deluge(insecure_web)
    f_good = audit_deluge(hardened_combined)
    rules = {f["rule"] for f in f_core + f_web}
    expected = {f"DELUGE-00{i}" for i in range(1, 10)}
    assert expected == rules, f"Mismatch: expected {expected}, got {rules}"
    assert len(f_good) == 0, f"Hardened had findings: {f_good}"
    # Regression: bool session_timeout must not trigger DELUGE-009
    f_bool = audit_deluge('{"session_timeout": false}')
    assert not any(f["rule"] == "DELUGE-009" for f in f_bool), "Bool false triggered DELUGE-009"
    # Regression: invalid JSON returns DELUGE-PARSE cleanly
    f_bad = audit_deluge("{invalid json")
    assert any(f["rule"] == "DELUGE-PARSE" for f in f_bad), "Missing DELUGE-PARSE"
    print(f"P07 Deluge self-test PASS (core={len(f_core)}, web={len(f_web)}, hardened=0, edge_cases=OK)")

def main():
    ap = argparse.ArgumentParser(description="Deluge core.conf/web.conf Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to core.conf or web.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide a Deluge .conf path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        findings = audit_deluge(f.read())
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for item in findings:
            print(f"[{item['severity']}] {item['rule']}: {item['message']}")
    sys.exit(1 if findings else 0)

if __name__ == "__main__":
    main()
