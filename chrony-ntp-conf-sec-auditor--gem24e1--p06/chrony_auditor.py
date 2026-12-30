#!/usr/bin/env python3
"""Static security auditor for chrony.conf (NTP/NTS authentication & amplification hardening)."""
import argparse, json, sys

OPEN_NETS = {"all", "0/0", "0.0.0.0", "0.0.0.0/0", "::/0", "::"}
LOCAL_NETS = {"127.0.0.1", "127.0.0.1/32", "::1", "::1/128", "localhost"}

def strip_comment(line: str) -> str:
    s = line.strip()
    if not s or s[0] in ("#", "!", ";", "%"):
        return ""
    out, in_q = [], None
    for ch in s:
        if in_q:
            out.append(ch)
            if ch == in_q:
                in_q = None
        else:
            if ch in ('"', "'"):
                in_q = ch; out.append(ch)
            elif ch in ("#", ";", "!", "%"):
                break
            else:
                out.append(ch)
    return "".join(out).strip()

def audit_chrony(text: str):
    findings = []
    def add(rule_id, sev, line, msg):
        findings.append({"rule_id": rule_id, "severity": sev, "line": line, "message": msg})

    sources = []
    unauth_sources = []
    last_cmdport = None
    has_minsources = False
    has_user = False

    for idx, raw in enumerate(text.splitlines(), 1):
        line = strip_comment(raw)
        if not line:
            continue
        parts = line.split()
        cmd = parts[0].lower()
        rest = parts[1:]

        if cmd in ("server", "pool", "peer"):
            sources.append((idx, cmd, rest))
            lower_rest = [t.lower() for t in rest]
            if "nts" not in lower_rest and "key" not in lower_rest:
                unauth_sources.append((idx, rest[0] if rest else cmd))
        elif cmd == "allow":
            target = rest[0].lower() if rest else "all"
            if target in OPEN_NETS:
                add("CHR-001", "HIGH", idx, f"Open NTP 'allow' directive ('{line}') exposes server to NTP amplification / reflection abuse.")
        elif cmd == "cmdallow":
            target = rest[0].lower() if rest else "all"
            if target in OPEN_NETS:
                add("CHR-002", "HIGH", idx, f"Open remote command access '{line}'; restrict cmdallow to localhost or disable cmdport.")
            elif target not in LOCAL_NETS:
                add("CHR-003", "MEDIUM", idx, f"Remote chronyc command access enabled via '{line}'; verify strict ACL.")
        elif cmd == "cmdport":
            if rest:
                last_cmdport = (idx, rest[0])
                if rest[0] != "0":
                    add("CHR-004", "MEDIUM", idx, f"Remote UDP command port enabled ('{line}'); prefer 'cmdport 0' to restrict chronyc to Unix socket.")
        elif cmd == "minsources":
            has_minsources = True
            try:
                if int(rest[0]) < 2:
                    add("CHR-005", "MEDIUM", idx, f"'minsources {rest[0]}' allows single-source clock skew/spoofing; recommend >= 2.")
            except (IndexError, ValueError):
                pass
        elif cmd == "makestep":
            if len(rest) >= 2:
                try:
                    if int(rest[1]) < 0:
                        add("CHR-006", "MEDIUM", idx, f"'makestep {rest[0]} {rest[1]}' allows unlimited clock jumps at any uptime; use positive boot-only limit (e.g. 3).")
                except ValueError:
                    pass
        elif cmd == "user":
            has_user = True
            if rest and rest[0].lower() in ("root", "0"):
                add("CHR-007", "HIGH", idx, "Running chronyd as 'user root' violates least privilege.")

    for ln, host in unauth_sources:
        add("CHR-008", "HIGH", ln, f"Time source '{host}' lacks 'nts' (Network Time Security) or symmetric 'key' authentication.")
    if len(sources) == 1 and sources[0][1] == "server":
        add("CHR-009", "MEDIUM", sources[0][0], "Only a single 'server' configured; add redundant sources or a 'pool' to resist falsetickers.")
    if not last_cmdport or last_cmdport[1] != "0":
        add("CHR-010", "LOW", last_cmdport[0] if last_cmdport else 1, "Effective 'cmdport' is not 0; explicitly set 'cmdport 0' to disable UDP command socket.")
    if not has_minsources:
        add("CHR-011", "LOW", 1, "'minsources' is not set; set 'minsources 2' for multi-source agreement.")
    if not has_user:
        add("CHR-012", "LOW", 1, "Explicit non-root 'user _chrony' (or chrony) directive not found.")

    return findings

def self_test():
    bad = """
    server time.cloudflare.com iburst nts
    server unauth.example.com iburst
    allow ALL
    cmdallow 0/0
    cmdport 0
    cmdport 323
    makestep 1.0 -1
    user root
    """
    fb = audit_chrony(bad)
    ids = {f["rule_id"] for f in fb}
    for req in ("CHR-001", "CHR-002", "CHR-004", "CHR-006", "CHR-007", "CHR-008", "CHR-010"):
        assert req in ids, f"Missing {req} in {ids}"

    good = """
    server time.cloudflare.com iburst nts
    server nts.netnod.se iburst nts
    minsources 2
    makestep 1.0 3
    cmdport 0
    cmdallow 127.0.0.1
    user _chrony
    allow 10.0.0.0/24
    """
    fg = audit_chrony(good)
    assert len(fg) == 0, f"Expected 0 findings on hardened chrony.conf, got {fg}"
    print(f"[PASS] chrony_auditor V3 self-test passed (bad={len(fb)} findings, good=0 findings)")

def main():
    ap = argparse.ArgumentParser(description="Audit chrony.conf for NTP/NTS security hardening")
    ap.add_argument("config", nargs="?", help="Path to chrony.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.config:
        ap.error("Provide chrony.conf path or --self-test")
    with open(args.config, "r", encoding="utf-8") as f:
        findings = audit_chrony(f.read())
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
