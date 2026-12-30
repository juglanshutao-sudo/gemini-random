#!/usr/bin/env python3
"""Static security auditor for Net-SNMP snmpd.conf."""
import argparse, json, shlex, sys

DEFAULT_COMMUNITIES = {"public", "private", "community", "snmp", "admin", "cisco"}
OPEN_SRCS = {"default", "0.0.0.0/0", "::/0", "0.0.0.0"}

def parse_line(raw: str):
    s = raw.strip()
    if not s or s.startswith("#"):
        return []
    out, in_q = [], None
    for ch in s:
        if in_q:
            out.append(ch)
            if ch == in_q:
                in_q = None
        else:
            if ch in ('"', "'"):
                in_q = ch; out.append(ch)
            elif ch == "#":
                break
            else:
                out.append(ch)
    cleaned = "".join(out).strip()
    if not cleaned:
        return []
    try:
        return shlex.split(cleaned)
    except ValueError:
        return cleaned.split()

def strip_flag_args(toks, flags_with_val):
    pos = []
    i = 0
    while i < len(toks):
        if toks[i] in flags_with_val and i + 1 < len(toks):
            i += 2
        else:
            pos.append(toks[i]); i += 1
    return pos

def audit_snmpd(text: str):
    findings = []
    def add(rule_id, sev, line, msg):
        findings.append({"rule_id": rule_id, "severity": sev, "line": line, "message": msg})

    has_v3 = False
    for idx, raw in enumerate(text.splitlines(), 1):
        toks = parse_line(raw)
        if not toks:
            continue
        cmd = toks[0].lower()

        if cmd in ("rocommunity", "rocommunity6"):
            pos = strip_flag_args(toks[1:], {"-s", "-V"})
            comm = pos[0] if len(pos) > 0 else ""
            src = pos[1] if len(pos) > 1 else "default"
            if comm.lower() in DEFAULT_COMMUNITIES:
                add("SNMP-001", "HIGH", idx, f"Default/well-known SNMPv1/v2c community '{comm}' in '{cmd}'.")
            if src.lower() in OPEN_SRCS:
                add("SNMP-002", "HIGH", idx, f"Unrestricted source '{src}' for '{cmd} {comm}'; restrict to management subnet or migrate to SNMPv3.")
            else:
                add("SNMP-003", "MEDIUM", idx, f"Cleartext SNMPv1/v2c '{cmd}' enabled; prefer SNMPv3 authPriv.")
        elif cmd in ("rwcommunity", "rwcommunity6"):
            pos = strip_flag_args(toks[1:], {"-s", "-V"})
            comm = pos[0] if len(pos) > 0 else ""
            add("SNMP-004", "HIGH", idx, f"Cleartext read-write SNMPv1/v2c '{cmd} {comm}' allows unencrypted state modification.")
        elif cmd in ("com2sec", "com2sec6"):
            pos = strip_flag_args(toks[1:], {"-Cn"})
            src = pos[1] if len(pos) > 1 else "default"
            comm = pos[2] if len(pos) > 2 else ""
            if comm.lower() in DEFAULT_COMMUNITIES:
                add("SNMP-001", "HIGH", idx, f"Default community '{comm}' mapped in {cmd}.")
            if src.lower() in OPEN_SRCS:
                add("SNMP-002", "HIGH", idx, f"Unrestricted source '{src}' in {cmd}.")
        elif cmd == "createuser":
            has_v3 = True
            pos = strip_flag_args(toks[1:], {"-e"})
            uname = pos[0] if len(pos) > 0 else ""
            auth_proto = pos[1].upper() if len(pos) > 1 else ""
            priv_proto = pos[3].upper() if len(pos) > 3 else ""
            if not auth_proto:
                add("SNMP-005", "HIGH", idx, f"SNMPv3 user '{uname}' created without authentication.")
            elif auth_proto in ("MD5", "SHA", "SHA1"):
                add("SNMP-006", "MEDIUM", idx, f"Weak/legacy SNMPv3 auth hash '{auth_proto}'; prefer SHA-256 or SHA-512.")
            if not priv_proto:
                add("SNMP-007", "HIGH", idx, f"SNMPv3 user '{uname}' lacks privacy (encryption) protocol.")
            elif priv_proto == "DES":
                add("SNMP-008", "HIGH", idx, "Deprecated DES encryption in createUser; use AES/AES-128/AES-256.")
        elif cmd in ("rouser", "rwuser"):
            has_v3 = True
            pos = strip_flag_args(toks[1:], {"-s"})
            sec_level = pos[1].lower() if len(pos) > 1 else "auth"
            if sec_level in ("noauth", "noauthnopriv"):
                add("SNMP-009", "HIGH", idx, f"'{cmd}' permits unauthenticated '{sec_level}' access; require 'priv'.")
            elif sec_level in ("auth", "authnopriv"):
                add("SNMP-010", "MEDIUM", idx, f"'{cmd}' permits unencrypted '{sec_level}' access; require 'priv' (authPriv).")
        elif cmd in ("extend", "extend-sh", "exec", "sh", "pass", "pass_persist"):
            add("SNMP-011", "HIGH", idx, f"Command execution directive '{cmd}' enabled in snmpd.conf; review for RCE surface.")
        elif cmd == "agentaddress":
            val = " ".join(toks[1:]).lower()
            if any(w in val for w in ("0.0.0.0", "[::]", "udp:161", "tcp:161", "udp6:161")) and "127.0.0.1" not in val and "[::1]" not in val:
                add("SNMP-012", "LOW", idx, f"agentAddress '{val}' binds broadly; bind to management interface IP if possible.")

    if not has_v3:
        add("SNMP-013", "MEDIUM", 1, "No SNMPv3 users (createUser/rouser/rwuser) configured.")
    return findings

def self_test():
    bad = """
    agentAddress udp6:[::]:161
    rocommunity -s 10.0.0.0/8 public default
    com2sec6 -Cn ctx1 notConfigUser ::/0 private
    rwcommunity private 10.0.0.0/8
    createUser -e 0x80001f8880 legacyUser MD5 authpass123 DES privpass123
    rouser legacyUser noauth
    extend test /bin/sh -c "id"
    """
    fb = audit_snmpd(bad)
    ids = {f["rule_id"] for f in fb}
    for req in ("SNMP-001", "SNMP-002", "SNMP-004", "SNMP-006", "SNMP-008", "SNMP-009", "SNMP-011", "SNMP-012"):
        assert req in ids, f"Missing {req} in {ids}"

    good = """
    agentAddress udp:127.0.0.1:161
    createUser -e 0x80001f8880 monitorV3 SHA-256 "StrongAuthPass!" AES-256 "StrongPrivPass!"
    rouser monitorV3 priv
    """
    fg = audit_snmpd(good)
    assert len(fg) == 0, f"Expected 0 findings on hardened snmpd.conf, got {fg}"
    print(f"[PASS] snmpd_auditor V3 self-test passed (bad={len(fb)} findings incl. -s/-Cn/-e flags, good=0)")

def main():
    ap = argparse.ArgumentParser(description="Audit snmpd.conf for SNMPv1/v2c/v3 security risks")
    ap.add_argument("config", nargs="?", help="Path to snmpd.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.config:
        ap.error("Provide snmpd.conf path or --self-test")
    with open(args.config, "r", encoding="utf-8") as f:
        findings = audit_snmpd(f.read())
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (L{f['line']}): {f['message']}")
        if not findings:
            print("No security findings.")
    sys.exit(1 if any(f["severity"] == "HIGH" for f in findings) else 0)

if __name__ == "__main__":
    main()
