#!/usr/bin/env python3
"""Offline TLS/SSL Nginx/Apache/HAProxy Cipher & Protocol Policy Auditor CLI."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List

WEAK_PROTOS = {"sslv2", "sslv3", "tlsv1", "tlsv1.0", "tlsv1.1"}
WEAK_CIPHER_TOKENS = ("rc4", "3des", "des-cbc", "export", "null", "anon", "adh", "aecdh", "md5")
UNSAFE_META_GROUPS = {"all", "high", "default", "medium", "low"}


def _strip_comment(line: str) -> str:
    in_s = in_d = False
    out = []
    for i, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s and (i == 0 or line[i - 1] != '\\'):
            in_d = not in_d
        elif ch == '#' and not in_s and not in_d:
            break
        out.append(ch)
    return "".join(out).strip().rstrip(";")


def audit_tls_config(text: str) -> List[Dict]:
    findings: List[Dict] = []
    has_hsts = False
    has_pfs = False
    seen_ciphers = False

    for lno, raw in enumerate(text.splitlines(), 1):
        s = _strip_comment(raw)
        if not s:
            continue
        low = s.lower()

        if "strict-transport-security" in low:
            has_hsts = True
            m_age = re.search(r"max-age\s*=\s*(\d+)", low)
            if m_age and int(m_age.group(1)) < 15768000:
                findings.append({"rule": "TLS005", "severity": "MEDIUM", "line": lno, "message": f"HSTS max-age={m_age.group(1)}s is below 6 months (15768000s)."})

        if re.match(r"^(?:ssl_protocols|sslprotocol)\b", low):
            toks = re.split(r"[\s,]+", s)[1:]
            bad_p = []
            disabled = {t[1:].lower() for t in toks if t.startswith("-")}
            for t in toks:
                if t.startswith("-"):
                    continue
                clean_t = t.lstrip("+").lower()
                if clean_t in WEAK_PROTOS:
                    bad_p.append(clean_t)
                elif clean_t == "all":
                    missing = [p for p in ("sslv3", "tlsv1", "tlsv1.1") if p not in disabled]
                    if missing:
                        bad_p.append(f"all(missing -{' -'.join(missing)})")
            if bad_p:
                findings.append({"rule": "TLS001", "severity": "CRITICAL", "line": lno, "message": f"Deprecated/broken TLS/SSL protocols enabled: {', '.join(bad_p)}."})

        if re.match(r"^ssl-default-bind-options\b", low):
            opts = {t.lower() for t in re.split(r"\s+", s)[1:]}
            min_ok = any(o in opts for o in ("ssl-min-ver", "no-tlsv11")) and ("ssl-min-ver" in opts or "no-tlsv10" in opts)
            if "force-tlsv10" in opts or "force-tlsv11" in opts or "force-sslv3" in opts or not min_ok:
                findings.append({"rule": "TLS001", "severity": "CRITICAL", "line": lno, "message": "HAProxy ssl-default-bind-options does not enforce TLS 1.2+ minimum version."})

        if re.match(r"^(?:ssl_ciphers|sslciphersuite|ssl-default-bind-ciphers|ssl-default-bind-ciphersuites)\b", low):
            seen_ciphers = True
            split_s = re.split(r"\s+", s, maxsplit=1)
            if len(split_s) < 2 or not split_s[1].strip("'\""):
                findings.append({"rule": "TLS002", "severity": "HIGH", "line": lno, "message": "Empty cipher directive falls back to library defaults."})
                continue
            val = split_s[1].strip("'\"")
            parts = [p.strip() for p in val.split(":") if p.strip()]
            bad_c = []
            for p in parts:
                if p.startswith(("!", "-")):
                    continue
                pl = p.lower()
                if "ecdhe" in pl or "dhe" in pl or "tls_aes" in pl or "tls_chacha20" in pl:
                    has_pfs = True
                is_aead = ("gcm" in pl) or ("poly1305" in pl) or ("ccm" in pl)
                is_cbc_sha2 = (not is_aead) and (pl.endswith("-sha256") or pl.endswith("-sha384"))
                if any(w in pl for w in WEAK_CIPHER_TOKENS) or pl in UNSAFE_META_GROUPS or pl.endswith("-sha") or pl.endswith("_sha") or is_cbc_sha2:
                    bad_c.append(p)
            if bad_c:
                findings.append({"rule": "TLS002", "severity": "HIGH", "line": lno, "message": f"Weak, CBC, or overly broad cipher tokens enabled: {', '.join(bad_c)}."})

        if re.match(r"^ssl_session_tickets\s+on\b", low):
            findings.append({"rule": "TLS004", "severity": "MEDIUM", "line": lno, "message": "ssl_session_tickets on without key rotation weakens forward secrecy."})

    if seen_ciphers and not has_pfs:
        findings.append({"rule": "TLS003", "severity": "HIGH", "line": 1, "message": "No Perfect Forward Secrecy (ECDHE/DHE/TLS 1.3) cipher suite found."})
    if not has_hsts:
        findings.append({"rule": "TLS006", "severity": "MEDIUM", "line": 1, "message": "Missing Strict-Transport-Security (HSTS) header."})
    return findings


def run_self_tests() -> int:
    bad = """
ssl_protocols TLSv1 TLSv1.1 TLSv1.2;
ssl_ciphers 'RC4-SHA:AES128-SHA:!aNULL';
ssl_session_tickets on;
add_header Strict-Transport-Security "max-age=3600";
"""
    r1 = {f["rule"] for f in audit_tls_config(bad)}
    assert {"TLS001", "TLS002", "TLS003", "TLS004", "TLS005"}.issubset(r1), f"Missing: {r1}"

    good = """
ssl_protocols TLSv1.2 TLSv1.3; # hardened -SSLv3
ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384:!RC4:!3DES:!aNULL';
ssl_session_tickets off;
add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
"""
    assert audit_tls_config(good) == [], f"Unexpected: {audit_tls_config(good)}"

    # V3 edge cases: HAProxy, Apache SSLProtocol all, CBC-SHA256, bare ssl_ciphers;
    haproxy_bad = """
ssl-default-bind-options no-sslv3
ssl-default-bind-ciphers HIGH:ECDHE-RSA-AES128-SHA256
"""
    r3 = {f["rule"] for f in audit_tls_config(haproxy_bad)}
    assert {"TLS001", "TLS002", "TLS006"}.issubset(r3), f"HAProxy missing: {r3}"

    apache_all = "SSLProtocol all -SSLv3\nssl_ciphers;\n"
    r4 = {f["rule"] for f in audit_tls_config(apache_all)}
    assert {"TLS001", "TLS002"}.issubset(r4), f"Apache all/bare missing: {r4}"

    print("tls_audit self-test: 4/4 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline TLS/SSL cipher & protocol policy auditor.")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.file:
        ap.error("Provide a config file path or --self-test")
    findings = audit_tls_config(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} L{f['line']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
