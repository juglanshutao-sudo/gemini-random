#!/usr/bin/env python3
"""EMQX (emqx.conf HOCON / Key-Value) MQTT Broker Security Configuration Auditor."""
import argparse, json, re, sys
from dataclasses import asdict, dataclass
from typing import List

@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str

def _strip_inline_comment(raw: str) -> str:
    in_q = None
    out = []
    i = 0
    while i < len(raw):
        ch = raw[i]
        if in_q:
            out.append(ch)
            if ch == in_q and (i == 0 or raw[i - 1] != "\\"):
                in_q = None
        else:
            if ch in ('"', "'"):
                in_q = ch
                out.append(ch)
            elif ch == "#" or (ch == "/" and i + 1 < len(raw) and raw[i + 1] == "/"):
                break
            else:
                out.append(ch)
        i += 1
    return "".join(out).strip()

def _strip_comments(text: str):
    out = []
    for ln, raw in enumerate(text.splitlines(), 1):
        s = _strip_inline_comment(raw)
        if s:
            out.append((ln, s))
    return out

def audit_emqx(text: str) -> List[Finding]:
    findings: List[Finding] = []
    lines = _strip_comments(text)

    # Track HOCON block state for listeners.tcp.* and listeners.ssl.*
    block_stack: List[str] = []
    tcp_blocks: List[dict] = []
    ssl_blocks: List[dict] = []
    cur_tcp = None
    cur_ssl = None
    tcp_depth = -1
    ssl_depth = -1

    for ln, line in lines:
        low = line.lower()

        # Detect start of listener blocks
        if re.search(r"listeners\.tcp\.\w+\s*\{", low) or (block_stack == ["listeners", "tcp"] and "{" in low):
            cur_tcp = {"line": ln, "enabled": True}
            tcp_blocks.append(cur_tcp)
            tcp_depth = len(block_stack) + 1
        elif re.search(r"listeners\.ssl\.\w+\s*\{", low) or (block_stack == ["listeners", "ssl"] and "{" in low):
            cur_ssl = {"line": ln, "enabled": True}
            ssl_blocks.append(cur_ssl)
            ssl_depth = len(block_stack) + 1
        elif re.search(r"listeners\.tcp\.\w+\.bind\s*=", low):
            tcp_blocks.append({"line": ln, "enabled": "enable = false" not in low})
        elif re.search(r"listeners\.ssl\.\w+\.bind\s*=", low):
            ssl_blocks.append({"line": ln, "enabled": "enable = false" not in low})
        elif re.search(r"listeners\.tcp\.\w+\.enable\s*=\s*false\b", low):
            if tcp_blocks:
                tcp_blocks[-1]["enabled"] = False
        elif re.search(r"listeners\.ssl\.\w+\.enable\s*=\s*false\b", low):
            if ssl_blocks:
                ssl_blocks[-1]["enabled"] = False

        # Update brace stack
        opens = line.count("{")
        closes = line.count("}")
        if opens:
            hdr = low.split("{", 1)[0].strip()
            for part in [p for p in hdr.split(".") if p]:
                block_stack.append(part)
            # Ensure stack grows by at least opens
            while len(block_stack) < opens:
                block_stack.append("_")

        if cur_tcp is not None and re.search(r"\benable\s*=\s*false\b", low):
            cur_tcp["enabled"] = False
        if cur_ssl is not None and re.search(r"\benable\s*=\s*false\b", low):
            cur_ssl["enabled"] = False

        if closes:
            for _ in range(closes):
                if block_stack:
                    block_stack.pop()
            if cur_tcp is not None and len(block_stack) < tcp_depth:
                cur_tcp = None
                tcp_depth = -1
            if cur_ssl is not None and len(block_stack) < ssl_depth:
                cur_ssl = None
                ssl_depth = -1

        # EMQX-001: allow_anonymous = true
        if re.search(r"\ballow_anonymous\s*=\s*true\b", low):
            findings.append(Finding("EMQX-001", "CRITICAL", ln, "Anonymous MQTT clients are permitted (allow_anonymous = true).", "Set allow_anonymous = false and configure built-in/JWT/mTLS authentication."))
        # EMQX-002: authorization.no_match = allow / acl_nomatch = allow
        if re.search(r"\b(?:no_match|acl_nomatch)\s*=\s*allow\b", low):
            findings.append(Finding("EMQX-002", "HIGH", ln, "Authorization default policy fails open (no_match / acl_nomatch = allow).", "Set authorization.no_match = deny."))
        # EMQX-003: verify = verify_none or fail_if_no_peer_cert = false
        if re.search(r"\bverify\s*=\s*verify_none\b", low):
            findings.append(Finding("EMQX-003", "HIGH", ln, "TLS peer certificate verification is disabled (verify = verify_none).", "Set verify = verify_peer and fail_if_no_peer_cert = true for mTLS."))
        elif re.search(r"\bfail_if_no_peer_cert\s*=\s*false\b", low):
            findings.append(Finding("EMQX-003", "MEDIUM", ln, "mTLS allows clients without certificates (fail_if_no_peer_cert = false).", "Set fail_if_no_peer_cert = true when mutual TLS is required."))
        # EMQX-004: Default dashboard password "public"
        if re.search(r"\bdefault_password\s*=\s*[\"']?public[\"']?\b", low):
            findings.append(Finding("EMQX-004", "CRITICAL", ln, "EMQX Dashboard uses default password 'public'.", "Rotate dashboard.default_password immediately via secret injection."))
        # EMQX-005: Legacy TLS versions (tlsv1, tlsv1.0, tlsv1.1)
        if re.search(r"versions\s*=.*\btlsv1(?:\.0|\.1)?(?![.\d])", low):
            findings.append(Finding("EMQX-005", "HIGH", ln, "Deprecated TLS protocol version (TLSv1.0/1.1) enabled.", "Restrict versions to [tlsv1.3, tlsv1.2]."))

    # EMQX-006: Enabled plaintext TCP listeners
    for tb in tcp_blocks:
        if tb["enabled"]:
            findings.append(Finding("EMQX-006", "MEDIUM", tb["line"], "Enabled plaintext MQTT TCP listener configured.", "Disable plaintext TCP listener (enable = false) and enforce listeners.ssl.default (8883)."))

    # EMQX-007: No enabled SSL/TLS listener
    if not any(sb["enabled"] for sb in ssl_blocks):
        findings.append(Finding("EMQX-007", "HIGH", 1, "No enabled MQTT TLS/SSL listener (listeners.ssl.*) configured.", "Configure an enabled listeners.ssl.default on port 8883 with valid TLS certificates."))
    return findings

def run_self_test() -> int:
    hardened = """
allow_anonymous = false # disabled
authorization.no_match = deny
dashboard.default_password = "${EMQX_DASHBOARD_PW}"
listeners.tcp.default {
  bind = "0.0.0.0:1883"
  enable = false
}
listeners.ssl.default {
  bind = "0.0.0.0:8883"
  enable = true
  ssl_options {
    verify = verify_peer
    fail_if_no_peer_cert = true
    versions = [tlsv1.3, tlsv1.2] // modern TLS only, no tlsv1
  }
}
"""
    vuln = """
allow_anonymous = true
authorization.no_match = allow
dashboard.default_password = "public"
listeners.tcp.default.bind = "0.0.0.0:1883"
listeners.ssl.default {
  bind = "0.0.0.0:8883"
  enable = false
}
ssl_options.verify = verify_none
ssl_options.versions = [tlsv1.1, tlsv1.2]
"""
    f1 = audit_emqx(hardened)
    assert len(f1) == 0, f"Hardened failed: {f1}"
    f2 = audit_emqx(vuln)
    ids = {f.rule_id for f in f2}
    assert {"EMQX-001", "EMQX-002", "EMQX-003", "EMQX-004", "EMQX-005", "EMQX-006", "EMQX-007"}.issubset(ids), f"Missing: {ids}"
    print("SELF-TEST PASSED: 2/2 EMQX emqx.conf security audit suites verified (incl. multi-line HOCON enable=false & inline comments).")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = sys.stdin.read()
    res = audit_emqx(text)
    if args.json:
        print(json.dumps([asdict(x) for x in res], indent=2, ensure_ascii=False))
    else:
        for f in res:
            print(f"[{f.severity}] {f.rule_id} (L{f.line}): {f.message}")
    sys.exit(1 if any(f.severity in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
