#!/usr/bin/env python3
"""Static security auditor for Conduwuit (Matrix homeserver) conduwuit.toml."""
import json
import sys
import tomllib

WEAK_TOKENS = {"token", "changeme", "secret", "matrix", "conduwuit", "123456", "password"}

def _is_public_addr(a):
    s = str(a).strip()
    return s in ("0.0.0.0", "::", "[::]") or s.startswith("0.0.0.0:") or s.startswith("[::]:") or s.startswith(":::")

def audit_conduwuit_toml(text):
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        return {"score": 0, "findings": [{"id": "CDW-000", "severity": "HIGH", "message": f"Invalid TOML syntax: {e}", "remediation": "Fix conduwuit.toml syntax errors."}]}
    g = data.get("global", data)
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    if g.get("allow_registration") is True:
        tok = str(g.get("registration_token", "") or "").strip()
        if not tok:
            add("CDW-001", "CRITICAL", "Open registration enabled (allow_registration=true) without a registration_token.", "Set registration_token to a high-entropy secret or disable allow_registration.")
        elif tok.lower() in WEAK_TOKENS or len(tok) < 12:
            add("CDW-002", "HIGH", f"Weak registration_token configured (len={len(tok)}).", "Generate a >=20-character random registration_token.")

    if g.get("emergency_password"):
        add("CDW-003", "CRITICAL", "emergency_password is active in config, allowing admin account takeover.", "Remove emergency_password immediately after recovery.")

    addrs = g.get("address", [])
    if isinstance(addrs, str):
        addrs = [addrs]
    has_tls = isinstance(g.get("tls"), dict) and bool(g["tls"].get("certs") and g["tls"].get("key"))
    if any(_is_public_addr(a) for a in addrs) and not has_tls:
        add("CDW-004", "HIGH", f"Public bind address {addrs} without native [global.tls] configured.", "Bind to 127.0.0.1 behind a TLS reverse proxy or configure [global.tls].")

    if g.get("allow_public_room_directory_without_auth") is True:
        add("CDW-005", "MEDIUM", "Unauthenticated public room directory listing is enabled.", "Set allow_public_room_directory_without_auth = false.")

    if g.get("allow_legacy_media") is True:
        add("CDW-006", "MEDIUM", "Unauthenticated legacy media endpoints (allow_legacy_media=true) enabled.", "Set allow_legacy_media = false to enforce Matrix 1.11 authenticated media.")

    if g.get("allow_federation", True) is True:
        ts = g.get("trusted_servers", [])
        if not ts:
            add("CDW-007", "LOW", "Federation enabled with empty trusted_servers list.", "Configure vetted trusted_servers notary keys or disable federation for private deployments.")

    max_req = g.get("max_request_size", 20_000_000)
    if isinstance(max_req, int) and not isinstance(max_req, bool) and max_req > 100_000_000:
        add("CDW-008", "MEDIUM", f"Excessive max_request_size={max_req} bytes (>100MB) increases DoS/disk-exhaustion risk.", "Cap max_request_size at <= 50_000_000 bytes.")

    score = max(0, 100 - sum({"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "findings": findings}

def run_tests():
    bad = """
[global]
server_name = "chat.example.org"
address = ["0.0.0.0:6167"]
allow_registration = true
registration_token = "   "
emergency_password = "recover-me-now"
allow_public_room_directory_without_auth = true
allow_legacy_media = true
allow_federation = true
trusted_servers = []
max_request_size = 500000000
"""
    r_bad = audit_conduwuit_toml(bad)
    ids = {f["id"] for f in r_bad["findings"]}
    assert ids == {"CDW-001","CDW-003","CDW-004","CDW-005","CDW-006","CDW-007","CDW-008"}, f"Got {ids}"

    r_mal = audit_conduwuit_toml("[global\naddress = [")
    assert r_mal["findings"][0]["id"] == "CDW-000"

    good = """
[global]
server_name = "chat.example.org"
address = ["127.0.0.1"]
allow_registration = true
registration_token = "K8v#2pQm9$rTx4!wZ7nL"
allow_public_room_directory_without_auth = false
allow_legacy_media = false
allow_federation = true
trusted_servers = ["matrix.org"]
max_request_size = 20000000
"""
    r_good = audit_conduwuit_toml(good)
    assert r_good["findings"] == [] and r_good["score"] == 100
    print(f"PASS Conduwuit auditor: bad_findings={len(r_bad['findings'])}, good_score={r_good['score']}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "--test":
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            print(json.dumps(audit_conduwuit_toml(f.read()), indent=2))
    else:
        run_tests()
