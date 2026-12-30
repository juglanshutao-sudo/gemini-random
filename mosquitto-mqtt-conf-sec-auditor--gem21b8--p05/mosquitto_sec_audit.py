#!/usr/bin/env python3
"""Eclipse Mosquitto MQTT mosquitto.conf Security Auditor (Batch 21 P05 — V3 Hardened)."""
import argparse
import json
import sys
from pathlib import Path

LOOPBACKS = {"127.0.0.1", "localhost", "::1", "[::1]"}


def _strip_comment(raw: str) -> str:
    in_q = None
    for idx, ch in enumerate(raw):
        if ch in ('"', "'"):
            in_q = None if in_q == ch else (ch if in_q is None else in_q)
        elif ch == "#" and in_q is None:
            return raw[:idx].strip()
    return raw.strip()


def parse_mosquitto_sections(text: str):
    """Parse global directives and per-listener scoped directive blocks."""
    global_kv = {}
    listeners = []
    cur_listener = None
    for raw in text.splitlines():
        line = _strip_comment(raw)
        if not line:
            continue
        parts = line.split(None, 1)
        key = parts[0].lower()
        val = parts[1].strip() if len(parts) > 1 else ""
        if key == "listener":
            lparts = val.split()
            port = lparts[0] if lparts else ""
            bind = lparts[1] if len(lparts) > 1 else "0.0.0.0"
            cur_listener = {"port": port, "bind": bind, "kv": {}}
            listeners.append(cur_listener)
        else:
            if cur_listener is not None:
                cur_listener["kv"][key] = val
            else:
                global_kv[key] = val
    return global_kv, listeners


def audit_mosquitto(text: str):
    global_kv, listeners = parse_mosquitto_sections(text)
    findings = []
    seen = set()

    def add(fid, sev, msg):
        key = (fid, msg)
        if key not in seen:
            seen.add(key)
            findings.append({"id": fid, "severity": sev, "msg": msg})

    scopes = listeners if listeners else [{"port": "1883", "bind": "0.0.0.0", "kv": {}}]
    per_listener = global_kv.get("per_listener_settings", "").lower() == "true"

    for lst in scopes:
        eff = dict(global_kv)
        eff.update(lst["kv"])
        # For TLS/protocol, always prefer listener-specific if multiple listeners exist
        l_kv = lst["kv"] if listeners else eff
        has_tls = bool(l_kv.get("certfile") and l_kv.get("keyfile") and (l_kv.get("cafile") or l_kv.get("capath")))
        if not listeners:
            has_tls = bool(eff.get("certfile") and eff.get("keyfile") and (eff.get("cafile") or eff.get("capath")))

        auth_src = l_kv if (per_listener and listeners) else eff
        if auth_src.get("allow_anonymous", "").lower() == "true":
            add("MQT-001", "CRITICAL", f"Listener {lst['port']}: allow_anonymous is true; unauthenticated clients can publish/subscribe.")

        if not (auth_src.get("password_file") or auth_src.get("auth_plugin") or auth_src.get("plugin") or auth_src.get("use_identity_as_username", "").lower() == "true"):
            add("MQT-002", "HIGH", f"Listener {lst['port']}: No authentication backend configured (password_file / auth_plugin / cert identity).")

        if not (auth_src.get("acl_file") or auth_src.get("auth_plugin") or auth_src.get("plugin")):
            add("MQT-003", "MEDIUM", f"Listener {lst['port']}: No topic-level access control (acl_file) configured.")

        if not has_tls:
            add("MQT-004", "HIGH", f"Listener {lst['port']}: TLS incomplete (require cafile/capath, certfile, and keyfile).")

        if lst["bind"] not in LOOPBACKS and not has_tls:
            add("MQT-005", "CRITICAL", f"Listener {lst['port']}: Plaintext MQTT exposed on non-loopback address ({lst['bind']}).")

        if l_kv.get("protocol", "").lower() == "websockets" and not has_tls:
            add("MQT-006", "HIGH", f"Listener {lst['port']}: WebSockets listener enabled without TLS encryption.")

    return findings


def self_test():
    bad = """
    listener 1883 0.0.0.0
    allow_anonymous true
    protocol websockets
    """
    good = """
    listener 8883 [::1]
    allow_anonymous false
    password_file /etc/mosquitto/passwd
    acl_file /etc/mosquitto/acl
    cafile /etc/mosquitto/ca.crt
    certfile /etc/mosquitto/server.crt
    keyfile /etc/mosquitto/server.key
    """
    multi_mixed = """
    per_listener_settings true
    listener 8883 127.0.0.1
    allow_anonymous false
    password_file /etc/mosquitto/passwd
    acl_file /etc/mosquitto/acl
    cafile /etc/mosquitto/ca.crt
    certfile /etc/mosquitto/server.crt
    keyfile /etc/mosquitto/server.key

    listener 1884 0.0.0.0
    protocol websockets
    """
    fb = audit_mosquitto(bad)
    fg = audit_mosquitto(good)
    fm = audit_mosquitto(multi_mixed)
    assert len(fb) == 6, f"Expected 6 bad findings, got {fb}"
    assert len(fg) == 0, f"Expected 0 good findings, got {fg}"
    assert {"MQT-002", "MQT-004", "MQT-005", "MQT-006"}.issubset({f["id"] for f in fm}), f"Missed multi-listener gaps: {fm}"
    print(json.dumps({"self_test": "PASS", "bad": len(fb), "good": len(fg), "multi_listener": "PASS"}))


def main():
    ap = argparse.ArgumentParser(description="Mosquitto MQTT config security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.print_help()
        sys.exit(2)
    findings = audit_mosquitto(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings": findings}, indent=2, ensure_ascii=False))
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
