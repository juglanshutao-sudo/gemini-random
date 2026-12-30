#!/usr/bin/env python3
"""Static security auditor for stunnel.conf (global + per-service TLS/privilege checks)."""
import argparse, json, re, sys

WEAK_SSL = {"sslv2", "sslv3", "tlsv1", "tlsv1.1", "all"}
UNSAFE_OPTIONS = {"-NO_SSLV2", "-NO_SSLV3", "-NO_TLSV1", "-NO_TLSV1.1", "ALLOW_UNSAFE_LEGACY_RENEGOTIATION"}
WEAK_CIPHER_TOKEN_RE = re.compile(r"(?:^|[-_+])(?:RC4|DES|3DES|MD5|NULL|EXPORT|aNULL|eNULL|ADH|AECDH|ALL|DEFAULT)(?:$|[-_+])|@SECLEVEL=0", re.I)

def strip_comment(line: str) -> str:
    out, in_q, esc = [], None, False
    for ch in line:
        if esc:
            out.append(ch); esc = False; continue
        if ch == "\\" and in_q:
            out.append(ch); esc = True; continue
        if in_q:
            out.append(ch)
            if ch == in_q:
                in_q = None
        else:
            if ch in ('"', "'"):
                in_q = ch; out.append(ch)
            elif ch in (';', '#'):
                break
            else:
                out.append(ch)
    return "".join(out).strip()

def parse_stunnel(text: str):
    sections = {"__global__": []}
    cur = "__global__"
    for idx, raw in enumerate(text.splitlines(), 1):
        line = strip_comment(raw)
        if not line:
            continue
        m = re.match(r"^\[([^\]]+)\]$", line)
        if m:
            cur = m.group(1).strip()
            sections.setdefault(cur, [])
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            sections[cur].append((idx, k.strip().lower(), v.strip()))
    return sections

def audit_stunnel(text: str):
    sections = parse_stunnel(text)
    findings = []

    def add(rule_id, sev, section, line, msg):
        findings.append({"rule_id": rule_id, "severity": sev, "section": section, "line": line, "message": msg})

    g_map = {}
    for ln, k, v in sections.get("__global__", []):
        g_map.setdefault(k, []).append((ln, v))

    if "setuid" not in g_map:
        add("STUN-001", "HIGH", "__global__", 1, "Missing global 'setuid' privilege drop; stunnel may remain running as root.")
    else:
        for ln, v in g_map["setuid"]:
            if v.lower() in ("root", "0"):
                add("STUN-001", "HIGH", "__global__", ln, "Global 'setuid = root/0' does not drop root privileges.")

    if "setgid" not in g_map:
        add("STUN-002", "MEDIUM", "__global__", 1, "Missing global 'setgid' group privilege drop.")
    else:
        for ln, v in g_map["setgid"]:
            if v.lower() in ("root", "0"):
                add("STUN-002", "HIGH", "__global__", ln, "Global 'setgid = root/0' does not drop root group privileges.")

    if "chroot" not in g_map:
        add("STUN-003", "LOW", "__global__", 1, "Global 'chroot' jail is not configured.")

    if "fips" in g_map:
        for ln, v in g_map["fips"]:
            if v.lower() == "no":
                add("STUN-004", "LOW", "__global__", ln, "FIPS mode explicitly disabled ('fips = no').")

    for sec, items in sections.items():
        if sec == "__global__":
            continue
        s_map = {}
        for ln, k, v in items:
            s_map.setdefault(k, []).append((ln, v))

        is_client = any(v.lower() == "yes" for _, v in s_map.get("client", []))

        if "sslversion" in s_map:
            for ln, v in s_map["sslversion"]:
                if v.lower() in WEAK_SSL:
                    add("STUN-005", "HIGH", sec, ln, f"Weak or overly broad 'sslVersion = {v}'; enforce TLSv1.2+ via sslVersionMin.")
        if "sslversionmin" in s_map:
            for ln, v in s_map["sslversionmin"]:
                if v.lower() in ("sslv2", "sslv3", "tlsv1", "tlsv1.1"):
                    add("STUN-005", "HIGH", sec, ln, f"Deprecated minimum TLS version 'sslVersionMin = {v}'; require TLSv1.2+.")
        elif "sslversion" not in s_map:
            add("STUN-006", "MEDIUM", sec, items[0][0] if items else 1, "No explicit 'sslVersionMin' configured; set 'sslVersionMin = TLSv1.2'.")

        for key_name in ("ciphers", "ciphersuites"):
            for ln, v in s_map.get(key_name, []):
                bad_toks = []
                for tok in v.split(":"):
                    t = tok.strip()
                    if not t or t.startswith("!"):
                        continue
                    if WEAK_CIPHER_TOKEN_RE.search(t):
                        bad_toks.append(t)
                if bad_toks:
                    add("STUN-007", "HIGH", sec, ln, f"Weak/broad cipher token(s) {bad_toks} enabled in '{key_name} = {v}'.")

        if is_client:
            vc = any(v.lower() == "yes" for _, v in s_map.get("verifychain", []))
            vp = any(v.lower() == "yes" for _, v in s_map.get("verifypeer", []))
            if not (vc or vp):
                add("STUN-008", "HIGH", sec, items[0][0] if items else 1, "Client service lacks 'verifyChain = yes' (or verifyPeer); vulnerable to MITM.")
            if "checkhost" not in s_map and "checkip" not in s_map and "checkemail" not in s_map:
                add("STUN-009", "MEDIUM", sec, items[0][0] if items else 1, "Client service lacks 'checkHost'/'checkIP' peer identity check.")

        for ln, v in s_map.get("options", []):
            if v.upper() in UNSAFE_OPTIONS:
                add("STUN-010", "HIGH", sec, ln, f"Unsafe OpenSSL option '{v}' re-enables legacy protocol or renegotiation.")

    return findings

def self_test():
    bad_conf = """
    ; Insecure stunnel.conf
    setuid = root
    setgid = 0
    [legacy-client]
    client = yes
    accept = 127.0.0.1:8443
    connect = example.com:443
    sslVersion = TLSv1 ; legacy
    ciphers = HIGH:RC4-SHA:DEFAULT:@SECLEVEL=0:!aNULL
    options = -NO_SSLv3
    options = -NO_TLSv1
    """
    f_bad = audit_stunnel(bad_conf)
    ids_bad = {f["rule_id"] for f in f_bad}
    for req in ("STUN-001", "STUN-002", "STUN-005", "STUN-007", "STUN-008", "STUN-009", "STUN-010"):
        assert req in ids_bad, f"Expected {req} in {ids_bad}"
    assert sum(1 for f in f_bad if f["rule_id"] == "STUN-010") == 2

    good_conf = """
    setuid = stunnel4
    setgid = stunnel4
    chroot = /var/lib/stunnel4
    [secure-client]
    client = yes
    accept = 127.0.0.1:8443
    connect = api.example.com:443
    sslVersionMin = TLSv1.2
    ciphers = ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:!aNULL:!MD5:!RC4
    verifyChain = yes
    CAfile = /etc/ssl/certs/ca-certificates.crt
    checkHost = api.example.com
    options = NO_SSLv3
    """
    f_good = audit_stunnel(good_conf)
    assert len(f_good) == 0, f"Expected 0 findings on hardened config, got {f_good}"
    print(f"[PASS] stunnel_auditor V3 self-test passed (bad={len(f_bad)} findings incl. -NO_SSLv3/-NO_TLSv1, good=0)")

def main():
    ap = argparse.ArgumentParser(description="Audit stunnel.conf for TLS & privilege security risks")
    ap.add_argument("config", nargs="?", help="Path to stunnel.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.config:
        ap.error("Provide a stunnel.conf path or --self-test")
    with open(args.config, "r", encoding="utf-8") as f:
        findings = audit_stunnel(f.read())
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} ({f['section']}:L{f['line']}): {f['message']}")
        if not findings:
            print("No security findings.")
    sys.exit(1 if any(f["severity"] == "HIGH" for f in findings) else 0)

if __name__ == "__main__":
    main()
