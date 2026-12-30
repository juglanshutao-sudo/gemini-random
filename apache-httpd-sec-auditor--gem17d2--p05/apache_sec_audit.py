#!/usr/bin/env python3
"""Apache HTTPD Security Configuration Auditor (CIS Benchmark aligned).
Checks:
  APA-001: ServerTokens Prod & ServerSignature Off (independent checks)
  APA-002: Deprecated SSLProtocol (SSLv2/SSLv3/TLSv1.0/TLSv1.1) with -negation awareness
  APA-003: Directory listing enabled (Options Indexes without -Indexes)
  APA-004: TraceEnable not Off (XST risk)
  APA-005: Missing HSTS or X-Content-Type-Options: nosniff (strict Header set/add/append/merge)
  APA-006: Permissive AllowOverride All
  APA-007: Exposed /server-status or /server-info in Location/LocationMatch (with ipaddress + Require all denied)
"""
import argparse, ipaddress, json, re, sys
from pathlib import Path

def strip_comment(line: str) -> str:
    in_sq = in_dq = False
    out = []
    for ch in line:
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "#" and not in_sq and not in_dq:
            break
        out.append(ch)
    return "".join(out).strip()

def _is_loopback_ip_spec(tok: str) -> bool:
    t = tok.strip().strip('"\'')
    if t.lower() in ("localhost", "127.0.0.1", "::1"):
        return True
    try:
        net = ipaddress.ip_network(t, strict=False)
        return net.is_loopback
    except ValueError:
        return False

def audit_apache(text: str) -> list[dict]:
    findings = []
    has_tokens_prod = False
    has_sig_off = False
    has_trace_off = False
    has_hsts = False
    has_nosniff = False
    block_stack = []
    status_blocks = []  # list of dict(line, path, denied, restricted_loopback, open_req)

    for lineno, raw in enumerate(text.splitlines(), 1):
        clean = strip_comment(raw)
        if not clean:
            continue
        cl = clean.lower()

        m_open = re.match(r"^<\s*(locationmatch|location|directory|virtualhost)\b([^>]*)>", clean, re.I)
        if m_open:
            tag = m_open.group(1).lower()
            arg = m_open.group(2).strip().strip('"\'')
            block_stack.append((tag, arg))
            if tag in ("location", "locationmatch") and re.search(r"/server-(?:status|info)", arg, re.I):
                status_blocks.append({"line": lineno, "path": arg, "denied": False, "loopback_only": False, "has_require": False, "open_req": False})
            continue
        m_close = re.match(r"^<\s*/\s*(locationmatch|location|directory|virtualhost)\s*>", clean, re.I)
        if m_close:
            if block_stack:
                block_stack.pop()
            continue

        # Inside status/info Location block
        if status_blocks and block_stack and block_stack[-1][0] in ("location", "locationmatch") and re.search(r"/server-(?:status|info)", block_stack[-1][1], re.I):
            sb = status_blocks[-1]
            if re.match(r"^require\s+all\s+denied\b", cl):
                sb["denied"] = True; sb["has_require"] = True
            elif re.match(r"^require\s+all\s+granted\b", cl):
                sb["open_req"] = True; sb["has_require"] = True
            elif re.match(r"^require\s+(?:local|ip)\b", cl):
                sb["has_require"] = True
                if re.match(r"^require\s+local\b", cl):
                    sb["loopback_only"] = True
                else:
                    toks = clean.split()[2:]
                    if toks and all(_is_loopback_ip_spec(t) for t in toks):
                        sb["loopback_only"] = True
                    else:
                        sb["open_req"] = True

        # APA-001: ServerTokens & ServerSignature
        if re.match(r"^servertokens\s+", cl):
            val = cl.split(None, 1)[1].strip()
            if val == "prod":
                has_tokens_prod = True
            else:
                findings.append({"rule": "APA-001", "severity": "MEDIUM", "line": lineno, "message": f"ServerTokens is '{val}' instead of 'Prod'."})
        elif re.match(r"^serversignature\s+", cl):
            val = cl.split(None, 1)[1].strip()
            if val == "off":
                has_sig_off = True
            else:
                findings.append({"rule": "APA-001", "severity": "MEDIUM", "line": lineno, "message": f"ServerSignature is '{val}' instead of 'Off'."})

        # APA-002: SSLProtocol
        elif re.match(r"^sslprotocol\s+", cl):
            toks = cl.split()[1:]
            bad = [t for t in toks if not t.startswith("-") and re.fullmatch(r"(?:sslv[23]|tlsv1(?:\.0|\.1)?)", t.lstrip("+"))]
            if bad:
                findings.append({"rule": "APA-002", "severity": "HIGH", "line": lineno, "message": f"Deprecated SSLProtocol enabled: {', '.join(bad)}."})

        # APA-003: Options Indexes (order-aware)
        elif re.match(r"^options\s+", cl):
            toks = cl.split()[1:]
            indexes_on = False
            for t in toks:
                if t in ("indexes", "+indexes", "all"):
                    indexes_on = True
                elif t == "-indexes":
                    indexes_on = False
            if indexes_on:
                findings.append({"rule": "APA-003", "severity": "MEDIUM", "line": lineno, "message": "Directory listing enabled via Options Indexes."})

        # APA-004: TraceEnable
        elif re.match(r"^traceenable\s+", cl):
            val = cl.split(None, 1)[1].strip()
            if val == "off":
                has_trace_off = True
            else:
                findings.append({"rule": "APA-004", "severity": "MEDIUM", "line": lineno, "message": f"TraceEnable is '{val}'; set to 'Off' to prevent XST."})

        # APA-005: Strict Header directive
        elif re.match(r"^header\s+(?:always\s+)?(?:set|add|append|merge)\s+", cl):
            if "strict-transport-security" in cl:
                m_age = re.search(r"max-age=(\d+)", cl)
                if m_age and int(m_age.group(1)) >= 15768000:
                    has_hsts = True
            if "x-content-type-options" in cl and "nosniff" in cl:
                has_nosniff = True

        # APA-006: AllowOverride All
        elif re.match(r"^allowoverride\s+all\b", cl):
            findings.append({"rule": "APA-006", "severity": "LOW", "line": lineno, "message": "AllowOverride All permits arbitrary .htaccess overrides."})

    if not has_tokens_prod and not any(f["rule"] == "APA-001" and "ServerTokens" in f["message"] for f in findings):
        findings.append({"rule": "APA-001", "severity": "MEDIUM", "line": 0, "message": "Missing explicit 'ServerTokens Prod'."})
    if not has_sig_off and not any(f["rule"] == "APA-001" and "ServerSignature" in f["message"] for f in findings):
        findings.append({"rule": "APA-001", "severity": "MEDIUM", "line": 0, "message": "Missing explicit 'ServerSignature Off'."})
    if not has_trace_off and not any(f["rule"] == "APA-004" for f in findings):
        findings.append({"rule": "APA-004", "severity": "MEDIUM", "line": 0, "message": "Missing explicit 'TraceEnable Off'."})
    if not has_hsts:
        findings.append({"rule": "APA-005", "severity": "MEDIUM", "line": 0, "message": "Missing valid HSTS Header (max-age >= 15768000)."})
    if not has_nosniff:
        findings.append({"rule": "APA-005", "severity": "LOW", "line": 0, "message": "Missing 'Header always set X-Content-Type-Options \"nosniff\"'."})

    for sb in status_blocks:
        if sb["denied"]:
            continue
        if sb["open_req"] or not sb["loopback_only"]:
            findings.append({"rule": "APA-007", "severity": "HIGH", "line": sb["line"], "message": f"Exposed {sb['path']} without strict loopback restriction or 'Require all denied'."})
    return findings

def self_test():
    bad = """
ServerTokens Full
SSLProtocol all -SSLv3 +TLSv1.1
Options +Indexes
TraceEnable on
AllowOverride All
CustomLog "/var/log/x-content-type-options-nosniff" common
Header unset Strict-Transport-Security "max-age=31536000"
<Location /server-status>
  Require all granted
</Location>
<LocationMatch "^/server-info$">
  Require ip 127.0.0.10 10.0.0.1
</LocationMatch>
"""
    f_bad = audit_apache(bad)
    rules = {f["rule"] for f in f_bad}
    assert rules == {"APA-001", "APA-002", "APA-003", "APA-004", "APA-005", "APA-006", "APA-007"}, f"Missing rules: {rules}"
    assert any("ServerSignature" in f["message"] for f in f_bad), "Missing ServerSignature check"
    assert sum(1 for f in f_bad if f["rule"] == "APA-007") == 2, "Expected 2 APA-007 findings"

    good = """
ServerTokens Prod
ServerSignature Off
SSLProtocol -all +TLSv1.2 +TLSv1.3
Options All -Indexes
TraceEnable Off
Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"
Header always set X-Content-Type-Options "nosniff"
<Location /server-status>
  Require all denied
</Location>
<Location /server-info>
  Require ip 127.0.0.0/8 ::1
</Location>
"""
    f_good = audit_apache(good)
    assert f_good == [], f"Expected 0 findings on hardened config, got {f_good}"
    print(json.dumps({"status": "PASS", "bad_findings": len(f_bad), "good_findings": 0}, indent=2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.config:
        ap.error("Provide an Apache config path or --self-test")
    findings = audit_apache(Path(args.config).read_text())
    print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)

if __name__ == "__main__":
    main()
