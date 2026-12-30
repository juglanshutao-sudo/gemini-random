#!/usr/bin/env python3
"""CoreDNS Corefile Security Configuration Auditor (V3, brace-stack AST parser).
Rules:
  DNS-001: Unrestricted AXFR zone transfer ('transfer' with 'to *')
  DNS-002: Missing 'loop' plugin alongside 'forward'
  DNS-003: Unencrypted plain-DNS upstream forwarding (recommend tls:// DoT)
  DNS-004: Open recursive forwarder without 'acl' restriction in root zone '.'
  DNS-005: 'debug' plugin enabled
  DNS-006: Missing 'cache' plugin for recursive forwarder
"""
import argparse, json, re, sys
from pathlib import Path

def _parse_blocks(text: str) -> list[dict]:
    blocks = []
    # Normalize single-line braces into tokenizable statements while keeping line numbers
    cur_zone = None
    depth = 0
    stack = []  # plugin names at depth >= 2
    for lineno, raw in enumerate(text.splitlines(), 1):
        clean = re.sub(r"#.*$", "", raw).strip()
        if not clean:
            continue
        # Split on braces while preserving them
        parts = re.split(r"([{}])", clean)
        for part in parts:
            p = part.strip()
            if not p:
                continue
            if p == "{":
                depth += 1
            elif p == "}":
                depth -= 1
                if stack and depth < len(stack) + 1:
                    stack.pop()
                if depth == 0 and cur_zone is not None:
                    blocks.append(cur_zone)
                    cur_zone = None
                    stack = []
            else:
                if depth == 0:
                    cur_zone = {"zone": p, "line": lineno, "stmts": []}
                elif cur_zone is not None:
                    toks = p.split()
                    cur_zone["stmts"].append((lineno, depth, list(stack), toks))
                    # If next token opens a sub-block, push plugin name
                    if depth == 1:
                        stack = [toks[0].lower()]
                    elif depth > len(stack):
                        stack.append(toks[0].lower())
    return blocks

def audit_corefile(text: str) -> list[dict]:
    findings = []
    for b in _parse_blocks(text):
        top_plugins = set()
        has_forward = False
        has_plain_fwd = False
        fwd_line = b["line"]
        for ln, depth, ancestors, toks in b["stmts"]:
            cmd = toks[0].lower()
            if depth == 1:
                top_plugins.add(cmd)
                if cmd == "transfer" and "*" in toks[1:]:
                    findings.append({"rule": "DNS-001", "severity": "CRITICAL", "line": ln, "zone": b["zone"], "message": "Unrestricted AXFR zone transfer ('to *')."})
                elif cmd == "forward":
                    has_forward = True; fwd_line = ln
                    upstreams = toks[2:]
                    if upstreams and any(not u.startswith(("tls://", "https://", "grpc://", "/etc/")) for u in upstreams):
                        has_plain_fwd = True
                elif cmd == "debug":
                    findings.append({"rule": "DNS-005", "severity": "LOW", "line": ln, "zone": b["zone"], "message": "'debug' plugin enabled in Corefile."})
            else:
                if "transfer" in ancestors and cmd == "to" and "*" in toks[1:]:
                    findings.append({"rule": "DNS-001", "severity": "CRITICAL", "line": ln, "zone": b["zone"], "message": "Unrestricted AXFR zone transfer ('to *') inside transfer block."})
        if has_forward:
            if "loop" not in top_plugins:
                findings.append({"rule": "DNS-002", "severity": "HIGH", "line": b["line"], "zone": b["zone"], "message": "Missing 'loop' plugin alongside 'forward'."})
            if has_plain_fwd:
                findings.append({"rule": "DNS-003", "severity": "MEDIUM", "line": fwd_line, "zone": b["zone"], "message": "Plaintext UDP/TCP upstream in 'forward'; prefer DNS-over-TLS (tls://)."})
            if b["zone"].startswith(".") and "acl" not in top_plugins:
                findings.append({"rule": "DNS-004", "severity": "HIGH", "line": b["line"], "zone": b["zone"], "message": "Root recursive forwarder lacks top-level 'acl' plugin."})
            if "cache" not in top_plugins:
                findings.append({"rule": "DNS-006", "severity": "LOW", "line": b["line"], "zone": b["zone"], "message": "Recursive forwarder missing 'cache' plugin."})
    return findings

def self_test():
    bad = """
.:53 { forward . 8.8.8.8 }
example.com:53 {
    transfer {
        except {
            foo
        }
        to *
    }
    debug
}
"""
    f_bad = audit_corefile(bad)
    rules = {f["rule"] for f in f_bad}
    assert rules == {"DNS-001", "DNS-002", "DNS-003", "DNS-004", "DNS-005", "DNS-006"}, f"Missing rules: {rules}"

    good = """
.:53 {
    errors
    loop
    acl {
        allow net 10.0.0.0/8 127.0.0.1/32
        block
    }
    forward . tls://1.1.1.1 tls://9.9.9.9 {
        tls_servername cloudflare-dns.com
    }
    cache 30
    transfer {
        to 10.0.0.53
    }
}
"""
    f_good = audit_corefile(good)
    assert f_good == [], f"Expected 0 findings on hardened Corefile, got {f_good}"
    print(json.dumps({"status": "PASS", "bad_findings": len(f_bad), "good_findings": 0}, indent=2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.config:
        ap.error("Provide Corefile path or --self-test")
    findings = audit_corefile(Path(args.config).read_text(encoding="utf-8"))
    print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)

if __name__ == "__main__":
    main()
