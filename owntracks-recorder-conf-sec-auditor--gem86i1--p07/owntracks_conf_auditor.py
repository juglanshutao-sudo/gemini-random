#!/usr/bin/env python3
"""Offline OwnTracks Recorder (.conf / .env) privacy & security auditor."""
import argparse, ipaddress, json, posixpath, re, sys
from pathlib import Path

WEAK_PASSWORDS = {"", "password", "changeme", "owntracks", "mqtt", "admin", "123456", "secret"}
EPHEMERAL_ROOTS = ("/tmp", "/var/tmp", "/dev/shm")


def _strip_unquoted_comment(val: str) -> str:
    if not val:
        return val
    if val[0] in ("'", '"'):
        q = val[0]
        i = 1
        while i < len(val):
            if val[i] == "\\" and q == '"' and i + 1 < len(val):
                i += 2
                continue
            if val[i] == q:
                return val[1:i]
            i += 1
        return val[1:]
    for idx, ch in enumerate(val):
        if ch == "#" and idx > 0 and val[idx - 1].isspace():
            return val[:idx].strip()
    return val.strip()


def parse_conf(text: str):
    cfg = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^export\s+", "", line)
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = _strip_unquoted_comment(v.strip())
        cfg[k] = (v, lineno)
    return cfg


def is_loopback(host: str) -> bool:
    h = host.strip().strip("[]").lower()
    if h == "localhost":
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


def _is_ephemeral_path(p: str) -> bool:
    norm = posixpath.normpath(p)
    return any(norm == r or norm.startswith(r + "/") for r in EPHEMERAL_ROOTS)


def audit_conf(text: str):
    cfg = parse_conf(text)
    findings = []

    def add(rule, sev, key, msg):
        line = cfg[key][1] if key in cfg else 0
        findings.append({"rule": rule, "severity": sev, "key": key, "line": line, "message": msg})

    # 1. HTTP host public bind (exposes GPS location history!)
    httphost = cfg.get("OTR_HTTPHOST", ("localhost", 0))[0]
    if httphost in ("0.0.0.0", "::", "*") or not is_loopback(httphost):
        add("OTR-001", "CRITICAL", "OTR_HTTPHOST",
            f"OTR_HTTPHOST={httphost} exposes unauthenticated GPS history HTTP API on non-loopback interface; bind 127.0.0.1 behind auth proxy.")

    # 2. MQTT plaintext or missing CAFILE
    port_raw = cfg.get("OTR_PORT", ("1883", 0))[0]
    try:
        port_num = int(port_raw)
    except ValueError:
        port_num = -1
        add("OTR-002", "MEDIUM", "OTR_PORT", f"OTR_PORT={port_raw} is not a valid integer port.")

    cafile = cfg.get("OTR_CAFILE", ("", 0))[0]
    host = cfg.get("OTR_HOST", ("localhost", 0))[0]
    if port_num == 8883 and not cafile:
        add("OTR-003", "HIGH", "OTR_CAFILE",
            "OTR_PORT=8883 specified without OTR_CAFILE; TLS certificate verification may fail or be bypassed.")
    elif port_num > 0 and not is_loopback(host) and not cafile:
        add("OTR-002", "HIGH", "OTR_PORT",
            f"Remote MQTT broker {host}:{port_num} lacks OTR_CAFILE TLS verification (use port 8883 with OTR_CAFILE).")

    # 3. Missing or weak MQTT auth
    user = cfg.get("OTR_USER", ("", 0))[0]
    pw = cfg.get("OTR_PASS", ("", 0))[0]
    if not is_loopback(host) and not user:
        add("OTR-004", "HIGH", "OTR_USER", "Remote MQTT connection has no OTR_USER authentication.")
    if user and (pw.lower() in WEAK_PASSWORDS or len(pw) < 12):
        add("OTR-005", "CRITICAL", "OTR_PASS", "OTR_PASS is empty, short (<12 chars), or uses a weak/default password.")

    # 4. Wildcard top-level topic subscription
    topics = cfg.get("OTR_TOPICS", ("owntracks/#", 0))[0]
    if topics.strip() in ("#", "/#"):
        add("OTR-006", "HIGH", "OTR_TOPICS",
            f"OTR_TOPICS='{topics}' subscribes to entire MQTT broker namespace; scope to 'owntracks/#' or specific user prefixes.")

    # 5. External reverse geocoding leaks GPS coordinates to third-party API
    geokey = cfg.get("OTR_GEOKEY", ("", 0))[0]
    if geokey:
        add("OTR-007", "LOW", "OTR_GEOKEY",
            "OTR_GEOKEY enabled: raw GPS coordinates are sent to external OpenCage/geocoding service (privacy trade-off).")

    # 6. Storage directory ephemeral or root
    store = cfg.get("OTR_STORAGEDIR", ("/var/spool/owntracks/recorder/store", 0))[0]
    if _is_ephemeral_path(store) or posixpath.normpath(store) == "/":
        add("OTR-008", "HIGH", "OTR_STORAGEDIR",
            f"OTR_STORAGEDIR={store} points to ephemeral (/tmp, /var/tmp, /dev/shm) or root directory.")

    # 7. Lua hook script injection surface
    lua = cfg.get("OTR_LUASCRIPT", ("", 0))[0]
    if lua and (_is_ephemeral_path(lua) or ".." in lua.split("/")):
        add("OTR-009", "CRITICAL", "OTR_LUASCRIPT",
            f"OTR_LUASCRIPT={lua} loads executable Lua hook from untrusted ephemeral or traversal path.")

    score = max(0, 100 - sum({"CRITICAL": 30, "HIGH": 18, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def self_test():
    bad = """
OTR_HTTPHOST=0.0.0.0 # exposed
OTR_HOST=mqtt.example.org
OTR_PORT=1883
OTR_USER=recorder
OTR_PASS=changeme
OTR_TOPICS=#
OTR_STORAGEDIR=/tmp/otr
OTR_LUASCRIPT=/dev/shm/hook.lua
"""
    rb = audit_conf(bad)
    rules = {f["rule"] for f in rb["findings"]}
    expected = {"OTR-001", "OTR-002", "OTR-005", "OTR-006", "OTR-008", "OTR-009"}
    assert expected.issubset(rules), f"Missing rules: {expected - rules}"

    # Verify IPv6 loopback [::1] doesn't trigger false positive on OTR-004
    v6 = "OTR_HTTPHOST=[::1]\nOTR_HOST=[::1]\nOTR_PORT=1883\nOTR_TOPICS=owntracks/#\n"
    rv6 = audit_conf(v6)
    assert rv6["total_findings"] == 0, f"IPv6 loopback FP: {rv6}"

    good = """
OTR_HTTPHOST=127.0.0.1
OTR_HTTPPORT=8083
OTR_HOST=mqtt.example.org
OTR_PORT=8883
OTR_CAFILE=/etc/ssl/certs/ca-certificates.crt
OTR_USER=otr_svc
OTR_PASS=9K#mP2vX!qR8zL4w
OTR_TOPICS=owntracks/#
OTR_STORAGEDIR=/var/spool/owntracks/recorder/store
"""
    rg = audit_conf(good)
    assert rg["total_findings"] == 0 and rg["score"] == 100, f"Unexpected findings: {rg}"
    print(f"OWNTRACKS_AUDIT_SELFTEST_PASS bad_findings={rb['total_findings']} bad_score={rb['score']} good_score={rg['score']}")


def main():
    ap = argparse.ArgumentParser(description="OwnTracks Recorder .conf/.env privacy & security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Specify a .conf/.env file or --self-test")
    res = audit_conf(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Score: {res['score']}/100 ({res['total_findings']} findings)")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule']} (line {f['line']}) {f['key']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
