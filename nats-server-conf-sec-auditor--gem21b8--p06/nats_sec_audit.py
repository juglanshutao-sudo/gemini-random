#!/usr/bin/env python3
"""NATS Server nats-server.conf Security Auditor (Batch 21 P06 — V3 Hardened)."""
import argparse
import json
import re
import sys
from pathlib import Path


def _strip_comments_quote_safe(text: str) -> str:
    out = []
    for raw in text.splitlines():
        in_q = None
        buf = []
        i = 0
        while i < len(raw):
            ch = raw[i]
            if ch in ('"', "'"):
                in_q = None if in_q == ch else (ch if in_q is None else in_q)
                buf.append(ch)
            elif in_q is None and ch == "#":
                break
            elif in_q is None and ch == "/" and i + 1 < len(raw) and raw[i + 1] == "/" and (i == 0 or raw[i - 1] != ":"):
                break
            else:
                buf.append(ch)
            i += 1
        line = "".join(buf).strip()
        if line:
            out.append(line)
    return "\n".join(out)


def _extract_balanced_block(text: str, name: str):
    m = re.search(rf'\b{name}\s*\{{', text)
    if not m:
        return None
    depth = 1
    idx = m.end()
    while idx < len(text) and depth > 0:
        if text[idx] == "{":
            depth += 1
        elif text[idx] == "}":
            depth -= 1
        idx += 1
    return text[m.end() : idx - 1] if depth == 0 else text[m.end() :]


def audit_nats(text: str):
    clean = _strip_comments_quote_safe(text)
    findings = []

    has_auth = bool(re.search(r'\b(authorization|accounts|operator|resolver)\s*[:={]', clean))
    if not has_auth:
        findings.append({"id": "NATS-001", "severity": "CRITICAL", "msg": "No authentication/authorization block (authorization/accounts/operator) configured."})

    # Match quoted or unquoted token/password values (including special chars & trailing , or })
    for m in re.finditer(r'\b(?:token|password)\s*[:=]\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s,};]+))', clean):
        val = m.group(1) if m.group(1) is not None else (m.group(2) if m.group(2) is not None else m.group(3))
        if len(val) < 12:
            findings.append({"id": "NATS-002", "severity": "HIGH", "msg": "Weak or short plaintext token/password (<12 chars) detected in config."})
            break

    tls_body = _extract_balanced_block(clean, "tls")
    if tls_body is None:
        findings.append({"id": "NATS-003", "severity": "CRITICAL", "msg": "TLS block is missing; client connections are plaintext."})
    else:
        if not ("cert_file" in tls_body and "key_file" in tls_body):
            findings.append({"id": "NATS-003", "severity": "HIGH", "msg": "TLS block misses cert_file or key_file."})
        if not re.search(r'\bverify\s*[:=]\s*true\b', tls_body, re.IGNORECASE):
            findings.append({"id": "NATS-004", "severity": "MEDIUM", "msg": "TLS client certificate verification (verify: true) is not enabled."})

    has_explicit_listen = bool(re.search(r'\blisten\s*[:=]', clean))
    if re.search(r'\blisten\s*[:=]\s*["\']?(0\.0\.0\.0|\[::\]):', clean) or (not has_explicit_listen and re.search(r'\bport\s*[:=]\s*\d+', clean)):
        findings.append({"id": "NATS-005", "severity": "HIGH", "msg": "Wildcard listen address (0.0.0.0/[::] or bare port without listen) exposes NATS on all interfaces."})

    https_m = re.search(r'\bhttps_port\s*[:=]\s*(\d+)', clean)
    has_real_https = bool(https_m and int(https_m.group(1)) > 0)
    http_m = re.search(r'\bhttp_port\s*[:=]\s*(\d+)', clean)
    if http_m and int(http_m.group(1)) > 0 and not has_real_https:
        findings.append({"id": "NATS-006", "severity": "MEDIUM", "msg": "Unencrypted monitoring http_port enabled without active https_port."})

    return findings


def self_test():
    bad = """
    port: 4222
    http_port: 8222
    https_port: 0
    token: "p@ss!1",
    """
    good = """
    listen: 127.0.0.1:4222
    https_port: 8222
    authorization {
      password: "ab#cdefghijklmnop"
    }
    tls {
      cipher_suites_meta { note: "nested" }
      cert_file: "/etc/nats/server.crt"
      key_file: "/etc/nats/server.key"
      verify: true
    }
    """
    fb = audit_nats(bad)
    fg = audit_nats(good)
    assert len(fb) == 5, f"Expected 5 bad findings, got {fb}"
    assert len(fg) == 0, f"Expected 0 good findings, got {fg}"
    print(json.dumps({"self_test": "PASS", "bad": len(fb), "good": len(fg), "nested_tls_and_quotes": "PASS"}))


def main():
    ap = argparse.ArgumentParser(description="NATS Server config security auditor")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.print_help()
        sys.exit(2)
    findings = audit_nats(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings": findings}, indent=2, ensure_ascii=False))
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
