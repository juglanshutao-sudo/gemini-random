#!/usr/bin/env python3
"""Transmission daemon settings.json offline RPC security auditor (Batch 82 P10)."""
import argparse
import json
import re
import sys
from pathlib import Path

TRANSMISSION_HASH_RE = re.compile(r"^\{[0-9a-fA-F]{40}.{8,}$")


def audit_transmission_settings(src: str) -> dict:
    try:
        cfg = json.loads(src)
    except json.JSONDecodeError as exc:
        return {
            "parsed_keys": 0,
            "score": 0,
            "findings": [{
                "id": "TRNS-000",
                "severity": "CRITICAL",
                "key": "settings.json",
                "message": f"Invalid JSON syntax: {exc}",
                "remediation": "Fix JSON syntax errors in settings.json.",
            }],
        }
    if not isinstance(cfg, dict):
        return {
            "parsed_keys": 0,
            "score": 0,
            "findings": [{
                "id": "TRNS-000",
                "severity": "CRITICAL",
                "key": "settings.json",
                "message": "settings.json root must be a JSON object",
                "remediation": "Ensure settings.json contains a top-level JSON dictionary.",
            }],
        }

    findings = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "id": rule_id, "severity": severity, "key": key,
            "message": message, "remediation": remediation,
        })

    if cfg.get("rpc-enabled", True):
        if cfg.get("rpc-authentication-required") is not True:
            add("TRNS-001", "CRITICAL", "rpc-authentication-required",
                "RPC authentication is disabled, allowing unauthenticated remote torrent/script control",
                "Set \"rpc-authentication-required\": true.")

        bind_addr = str(cfg.get("rpc-bind-address", "0.0.0.0")).strip()
        if bind_addr in ("0.0.0.0", "::", ""):
            add("TRNS-002", "HIGH", "rpc-bind-address",
                f"RPC binds to all interfaces ({bind_addr or '0.0.0.0'})",
                "Bind \"rpc-bind-address\": \"127.0.0.1\" behind an authenticated TLS reverse proxy.")

        if cfg.get("rpc-whitelist-enabled") is not True:
            add("TRNS-003", "HIGH", "rpc-whitelist-enabled",
                "RPC IP whitelist is disabled",
                "Enable \"rpc-whitelist-enabled\": true and restrict to loopback/LAN IPs.")
        else:
            wl = str(cfg.get("rpc-whitelist", ""))
            entries = [e.strip() for e in wl.split(",") if e.strip()]
            if not entries or any(e in ("*", "*.*.*.*", "0.0.0.0/0", "::/0") for e in entries):
                add("TRNS-004", "HIGH", "rpc-whitelist",
                    f"RPC IP whitelist is empty or contains wildcard entry ({wl})",
                    "Remove wildcards and allow only trusted IPs (e.g. 127.0.0.1,::1).")

        if cfg.get("rpc-host-whitelist-enabled") is not True:
            add("TRNS-005", "HIGH", "rpc-host-whitelist-enabled",
                "DNS rebinding protection (rpc-host-whitelist-enabled) is disabled (CVE-2018-5702 class risk)",
                "Set \"rpc-host-whitelist-enabled\": true and list allowed hostnames.")
        else:
            hwl = str(cfg.get("rpc-host-whitelist", ""))
            h_entries = [e.strip() for e in hwl.split(",") if e.strip()]
            if any(e in ("*", "*.*") for e in h_entries):
                add("TRNS-005", "HIGH", "rpc-host-whitelist",
                    f"rpc-host-whitelist contains wildcard ({hwl}), weakening DNS rebinding protection",
                    "Remove wildcards and enumerate explicit allowed hostnames.")

        rpc_pw = str(cfg.get("rpc-password", ""))
        if not rpc_pw:
            add("TRNS-006", "CRITICAL", "rpc-password",
                "rpc-password is empty",
                "Set a strong rpc-password (Transmission hashes it with '{<40-hex><8-salt>' on startup).")
        elif not TRANSMISSION_HASH_RE.fullmatch(rpc_pw):
            add("TRNS-007", "MEDIUM", "rpc-password",
                "rpc-password is not in Transmission's salted SHA-1 hash format ({<40-hex><8-salt>)",
                "Restart transmission-daemon so it hashes rpc-password, and verify file permissions 0600.")

    enc = cfg.get("encryption", 1)
    if isinstance(enc, int) and not isinstance(enc, bool) and enc < 2:
        add("TRNS-008", "LOW", "encryption",
            f"Peer transport encryption is not required (encryption={enc}; 2=required)",
            "Set \"encryption\": 2 to require encrypted peer connections.")

    if cfg.get("script-torrent-done-enabled") is True:
        add("TRNS-009", "MEDIUM", "script-torrent-done-enabled",
            "Post-download shell script execution is enabled (high impact if RPC is compromised)",
            "Disable script-torrent-done-enabled unless strictly needed with locked-down RPC.")

    umask = cfg.get("umask", 18)
    if isinstance(umask, int) and not isinstance(umask, bool) and (umask & 0o002) == 0:
        add("TRNS-010", "LOW", "umask",
            f"umask={umask} (octal {oct(umask)}) grants world-writable permissions to downloaded files",
            "Set \"umask\": 18 (022) or 63 (077).")

    score = max(0, 100 - sum({"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 4}[f["severity"]] for f in findings))
    return {"parsed_keys": len(cfg), "score": score, "findings": findings}


def self_test():
    insecure = json.dumps({
        "rpc-enabled": True,
        "rpc-authentication-required": False,
        "rpc-bind-address": "0.0.0.0",
        "rpc-whitelist-enabled": True,
        "rpc-whitelist": "127.0.0.1,*.*.*.*",
        "rpc-host-whitelist-enabled": False,
        "rpc-password": "plaintextpassword",
        "encryption": 0,
        "script-torrent-done-enabled": True,
        "umask": 0,
    })
    r_bad = audit_transmission_settings(insecure)
    ids_bad = {f["id"] for f in r_bad["findings"]}
    expected = {"TRNS-001", "TRNS-002", "TRNS-004", "TRNS-005", "TRNS-007", "TRNS-008", "TRNS-009", "TRNS-010"}
    assert ids_bad == expected, f"Expected {expected}, got {ids_bad}"

    hardened = json.dumps({
        "rpc-enabled": True,
        "rpc-authentication-required": True,
        "rpc-bind-address": "127.0.0.1",
        "rpc-whitelist-enabled": True,
        "rpc-whitelist": "127.0.0.1,::1",
        "rpc-host-whitelist-enabled": True,
        "rpc-host-whitelist": "transmission.example.com",
        "rpc-password": "{a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2AbCdEf12",
        "encryption": 2,
        "script-torrent-done-enabled": False,
        "umask": 18,
    })
    r_ok = audit_transmission_settings(hardened)
    assert r_ok["findings"] == [], f"Expected 0 findings, got {r_ok['findings']}"
    assert r_ok["score"] == 100

    # Adversarial checks: spoofed hash prefix, wildcard host-whitelist, malformed JSON
    adv = audit_transmission_settings(json.dumps({
        "rpc-enabled": True, "rpc-authentication-required": True, "rpc-bind-address": "127.0.0.1",
        "rpc-whitelist-enabled": True, "rpc-whitelist": "127.0.0.1",
        "rpc-host-whitelist-enabled": True, "rpc-host-whitelist": "*",
        "rpc-password": "{not-a-real-sha1-hash", "encryption": 2, "umask": 18,
    }))
    adv_ids = {f["id"] for f in adv["findings"]}
    assert "TRNS-005" in adv_ids and "TRNS-007" in adv_ids, adv_ids
    bad_json = audit_transmission_settings("{invalid")
    assert bad_json["findings"][0]["id"] == "TRNS-000"
    print(f"PASS P10 self_test | insecure_findings={len(r_bad['findings'])} | hardened_score={r_ok['score']}")


def main():
    ap = argparse.ArgumentParser(description="Transmission settings.json security auditor")
    ap.add_argument("settings_file", nargs="?", help="Path to settings.json")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.settings_file:
        ap.error("Provide settings_file or --self-test")
    res = audit_transmission_settings(Path(args.settings_file).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
