#!/usr/bin/env python3
"""Static security auditor for keepalived.conf (VRRP auth, script security & privilege hardening)."""
import argparse, json, sys

WEAK_PASSWORDS = {"1111", "1234", "123456", "password", "keepalived", "secret", "admin"}
UNSAFE_DIRS = ("/tmp/", "/var/tmp/", "/dev/shm/")

def strip_comment(line: str) -> str:
    out, in_q = [], None
    for ch in line:
        if in_q:
            out.append(ch)
            if ch == in_q:
                in_q = None
        else:
            if ch in ('"', "'"):
                in_q = ch; out.append(ch)
            elif ch in ("#", "!"):
                break
            else:
                out.append(ch)
    return "".join(out).strip()

def audit_keepalived(text: str):
    findings = []
    def add(rule_id, sev, line, msg):
        findings.append({"rule_id": rule_id, "severity": sev, "line": line, "message": msg})

    has_script_sec = False
    has_script_user = False
    has_vrrp_script_or_notify = False
    in_vrrp_inst = False
    vrrp_start_line = 0
    vrrp_name = ""
    vrrp_depth = 0
    vrrp_has_unicast = False
    vrrp_has_auth = False

    brace_depth = 0
    for idx, raw in enumerate(text.splitlines(), 1):
        line = strip_comment(raw)
        if not line:
            continue
        toks = line.split()
        cmd = toks[0].lower()

        if cmd == "enable_script_security":
            has_script_sec = True
        elif cmd == "script_user":
            has_script_user = True
            if len(toks) > 1 and toks[1].strip('"\'').lower() in ("root", "0"):
                add("KLV-001", "HIGH", idx, "Global 'script_user root' runs health/notify scripts with root privileges.")
        elif cmd == "vrrp_script" or cmd.startswith("notify"):
            has_vrrp_script_or_notify = True
            if cmd.startswith("notify") and any(d in line for d in UNSAFE_DIRS):
                add("KLV-002", "HIGH", idx, f"Notify script in world-writable temp path: '{line}'.")
        elif cmd == "script" and brace_depth >= 1:
            has_vrrp_script_or_notify = True
            if any(d in line for d in UNSAFE_DIRS):
                add("KLV-002", "HIGH", idx, f"VRRP health script in world-writable temp path: '{line}'.")
        elif cmd == "user" and brace_depth >= 1:
            if len(toks) > 1 and toks[1].strip('"\'').lower() in ("root", "0"):
                add("KLV-003", "HIGH", idx, "Per-script 'user root' runs VRRP script as root.")
        elif cmd == "auth_type" and in_vrrp_inst:
            vrrp_has_auth = True
            if len(toks) > 1 and toks[1].strip('"\'').upper() == "PASS":
                add("KLV-004", "MEDIUM", idx, "VRRP 'auth_type PASS' transmits cleartext 8-byte password (deprecated in RFC 5798); prefer IPsec/VLAN isolation or AH.")
        elif cmd == "auth_pass" and in_vrrp_inst:
            raw_pw = toks[1].strip('"\'') if len(toks) > 1 else ""
            if raw_pw.lower() in WEAK_PASSWORDS or len(raw_pw) < 6:
                add("KLV-005", "HIGH", idx, f"Weak/short VRRP 'auth_pass' detected (length={len(raw_pw)}).")
        elif cmd == "vrrp_instance":
            in_vrrp_inst = True
            vrrp_start_line = idx
            vrrp_name = toks[1] if len(toks) > 1 else "unknown"
            vrrp_depth = brace_depth
            vrrp_has_unicast = False
            vrrp_has_auth = False
        elif cmd == "unicast_peer" and in_vrrp_inst:
            vrrp_has_unicast = True

        brace_depth += line.count("{") - line.count("}")
        if in_vrrp_inst and brace_depth <= vrrp_depth and "}" in line:
            if not vrrp_has_unicast:
                add("KLV-006", "LOW", vrrp_start_line, f"VRRP instance '{vrrp_name}' uses multicast (no 'unicast_peer'); consider unicast on shared/cloud L2 networks.")
            if not vrrp_has_auth:
                add("KLV-007", "LOW", vrrp_start_line, f"VRRP instance '{vrrp_name}' has no authentication block; ensure dedicated VLAN/IPsec protection.")
            in_vrrp_inst = False

    if has_vrrp_script_or_notify and not has_script_sec:
        add("KLV-008", "HIGH", 1, "VRRP/notify scripts configured without 'enable_script_security' in global_defs (allows world-writable script execution as root).")
    if has_vrrp_script_or_notify and not has_script_user:
        add("KLV-009", "MEDIUM", 1, "VRRP/notify scripts configured without default non-root 'script_user' in global_defs.")

    return findings

def self_test():
    bad = """
    global_defs {
        router_id LVS_01
        script_user root
    }
    vrrp_script chk_web {
        script "/tmp/check.sh"
        interval 2
    }
    vrrp_instance VI_1 {
        state MASTER
        interface eth0
        virtual_router_id 51
        authentication {
            auth_type PASS
            auth_pass "1111"
        }
        notify_master "/dev/shm/takeover.sh"
    }
    """
    fb = audit_keepalived(bad)
    ids = {f["rule_id"] for f in fb}
    for req in ("KLV-001", "KLV-002", "KLV-004", "KLV-005", "KLV-006", "KLV-008"):
        assert req in ids, f"Missing {req} in {ids}"
    assert sum(1 for f in fb if f["rule_id"] == "KLV-002") == 2

    good = """
    global_defs {
        router_id LVS_SECURE
        enable_script_security
        script_user keepalived_script
    }
    vrrp_script chk_web {
        script "/usr/local/sbin/chk_web.sh"
        interval 2
    }
    vrrp_instance VI_1 {
        state BACKUP
        interface eth0
        virtual_router_id 51
        unicast_src_ip 10.0.1.10
        unicast_peer {
            10.0.1.11
        }
        authentication {
            auth_type AH
            auth_pass "X9#kQ2!m"
        }
    }
    """
    fg = audit_keepalived(good)
    assert len(fg) == 0, f"Expected 0 findings on hardened keepalived.conf, got {fg}"
    print(f"[PASS] keepalived_auditor V3 self-test passed (bad={len(fb)} findings, good=0 findings)")

def main():
    ap = argparse.ArgumentParser(description="Audit keepalived.conf for VRRP & script security")
    ap.add_argument("config", nargs="?", help="Path to keepalived.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.config:
        ap.error("Provide keepalived.conf path or --self-test")
    with open(args.config, "r", encoding="utf-8") as f:
        findings = audit_keepalived(f.read())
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
