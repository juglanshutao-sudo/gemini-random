#!/usr/bin/env python3
"""
RFC 8446 TLS 1.3 Cipher Suite & Handshake Config Security Auditor (P10).
Parses Nginx/HAProxy/OpenSSL/env-style TLS config snippets and audits:
  - TLS protocol versions (flags SSLv3, TLSv1, TLSv1.1)
  - IANA RFC 8446 TLS 1.3 cipher suites (flags TLS_AES_128_CCM_8_SHA256 64-bit tag & unknown/legacy suites)
  - 0-RTT early data replay exposure (ssl_early_data on without Early-Data header forwarding)
  - Key-exchange named groups (X25519 / secp256r1 / secp384r1)
  - Strict-Transport-Security (HSTS) header with positive max-age
"""
import argparse
import json
import re
from pathlib import Path

VALID_TLS13_SUITES = {
    "TLS_AES_256_GCM_SHA384": "STRONG",
    "TLS_CHACHA20_POLY1305_SHA256": "STRONG",
    "TLS_AES_128_GCM_SHA256": "STRONG",
    "TLS_AES_128_CCM_SHA256": "ACCEPTABLE",
    "TLS_AES_128_CCM_8_SHA256": "WEAK_64BIT_TAG",
}
DEPRECATED_PROTOCOLS = {"sslv2", "sslv3", "tlsv1", "tlsv1.0", "tlsv1.1", "tls1.0", "tls1.1"}
STRONG_GROUPS = {"x25519", "secp256r1", "prime256v1", "secp384r1", "x25519mlkem768"}

def strip_comments(text: str) -> str:
    cleaned = []
    for raw in text.splitlines():
        in_sq = in_dq = False
        out = []
        for ch in raw:
            if ch == "'" and not in_dq:
                in_sq = not in_sq
            elif ch == '"' and not in_sq:
                in_dq = not in_dq
            elif ch == "#" and not in_sq and not in_dq:
                break
            out.append(ch)
        line = "".join(out).strip()
        if line:
            cleaned.append(line)
    return "\n".join(cleaned)

def audit_tls_config(text: str) -> dict:
    findings = []

    def add(rule_id, severity, message, remediation):
        findings.append({
            "rule_id": rule_id,
            "severity": severity,
            "message": message,
            "remediation": remediation,
        })

    active = strip_comments(text)
    low = active.lower()

    # 1. Deprecated protocols
    proto_m = re.findall(r"(?:ssl_protocols|tls_protocols|min_tls_version)\s*[=:]?\s*([^;\n]+)", active, re.IGNORECASE)
    protos = []
    for m in proto_m:
        for tok in re.split(r"[\s,]+", m.strip()):
            t = tok.strip("'\"")
            if t:
                protos.append(t)
    bad_protos = [p for p in protos if p.lower() in DEPRECATED_PROTOCOLS]
    if bad_protos:
        add("TLS-001", "CRITICAL",
            f"Deprecated protocol(s) enabled: {', '.join(sorted(set(bad_protos)))}.",
            "Restrict protocols to TLSv1.3 (and optionally TLSv1.2 with AEAD-only ciphers).")
    if protos and not any(p.lower() in ("tlsv1.3", "tls1.3") for p in protos):
        add("TLS-002", "HIGH",
            "TLSv1.3 is not enabled in ssl_protocols.",
            "Enable TLSv1.3 per RFC 8446.")

    # 2. TLS 1.3 cipher suites
    cipher_m = re.findall(r'(?:ssl_conf_command\s+Ciphersuites|tls13_ciphers|ciphersuites)\s*[=:]?\s*[\'"]?([^;\'"\n]+)', active, re.IGNORECASE)
    suites = []
    for m in cipher_m:
        suites.extend([s.strip().upper() for s in re.split(r"[:,\s]+", m.strip()) if s.strip()])
    for s in suites:
        if s not in VALID_TLS13_SUITES:
            add("TLS-003", "HIGH",
                f"Non-RFC 8446 or legacy cipher suite '{s}' in TLS 1.3 Ciphersuites list.",
                "Use only IANA RFC 8446 suites: TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256:TLS_AES_128_GCM_SHA256.")
        elif VALID_TLS13_SUITES[s] == "WEAK_64BIT_TAG":
            add("TLS-004", "HIGH",
                "TLS_AES_128_CCM_8_SHA256 uses a truncated 64-bit authentication tag (RFC 8446 §B.4 warns against general use).",
                "Remove TLS_AES_128_CCM_8_SHA256 and use 128-bit-tag GCM or ChaCha20-Poly1305 suites.")

    # 3. 0-RTT Early Data replay risk
    if re.search(r"ssl_early_data\s+on\b", low):
        if not re.search(r"(?:proxy_set_header|http-request\s+set-header)\s+early-data\b", low):
            add("TLS-005", "HIGH",
                "TLS 1.3 0-RTT (ssl_early_data on) enabled without forwarding Early-Data replay-protection header (RFC 8470).",
                "Disable ssl_early_data or forward 'proxy_set_header Early-Data $ssl_early_data;' and reject non-idempotent requests.")

    # 4. Named groups / ECDH curves
    grp_m = re.findall(r'(?:ssl_ecdh_curve|tls_groups|groups)\s*[=:]?\s*[\'"]?([^;\'"\n]+)', active, re.IGNORECASE)
    if grp_m:
        grps = []
        for m in grp_m:
            grps.extend([g.strip().lower() for g in re.split(r"[:,\s]+", m.strip()) if g.strip()])
        if not any(g in STRONG_GROUPS for g in grps):
            add("TLS-006", "HIGH",
                f"Configured key-exchange groups ({', '.join(grps)}) lack X25519/P-256/P-384.",
                "Configure X25519:secp256r1:secp384r1 (or X25519MLKEM768 hybrid).")

    # 5. HSTS header check with positive max-age
    hsts_m = re.search(r"strict-transport-security[^\n;]*max-age\s*=\s*(\d+)", low)
    if not hsts_m or int(hsts_m.group(1)) <= 0:
        add("TLS-007", "MEDIUM",
            "Strict-Transport-Security (HSTS) header is missing or has max-age=0.",
            "Add 'Strict-Transport-Security: max-age=31536000; includeSubDomains'.")

    weights = {"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "findings_count": len(findings), "findings": findings}

def run_self_test():
    bad = """
    ssl_protocols TLSv1 TLSv1.1 TLSv1.2;
    ssl_conf_command Ciphersuites TLS_AES_128_CCM_8_SHA256:RC4-SHA;
    ssl_early_data on;
    # add_header Strict-Transport-Security "max-age=31536000" always;
    ssl_ecdh_curve secp192r1;
    """
    res_bad = audit_tls_config(bad)
    ids = {f["rule_id"] for f in res_bad["findings"]}
    assert {"TLS-001", "TLS-002", "TLS-003", "TLS-004", "TLS-005", "TLS-006", "TLS-007"}.issubset(ids), ids
    assert res_bad["score"] == 0, res_bad["score"]

    zero_hsts = """
    # ssl_protocols TLSv1;
    ssl_protocols "TLSv1.3";
    ssl_conf_command Ciphersuites tls_aes_256_gcm_sha384;
    ssl_ecdh_curve X25519;
    add_header Strict-Transport-Security "max-age=0" always;
    """
    res_zh = audit_tls_config(zero_hsts)
    assert [f["rule_id"] for f in res_zh["findings"]] == ["TLS-007"], res_zh

    good = """
    # legacy: ssl_protocols TLSv1;
    ssl_protocols TLSv1.3;
    ssl_conf_command Ciphersuites TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256:TLS_AES_128_GCM_SHA256;
    ssl_ecdh_curve X25519:secp256r1:secp384r1;
    ssl_early_data on;
    proxy_set_header Early-Data $ssl_early_data;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    """
    res_good = audit_tls_config(good)
    assert res_good["findings_count"] == 0 and res_good["score"] == 100, res_good
    print(f"RFC8446 TLS1.3 AUDITOR SELF-TEST PASS (bad_score={res_bad['score']}, good_score={res_good['score']})")

def main():
    ap = argparse.ArgumentParser(description="Audit TLS 1.3 (RFC 8446) cipher suites and handshake configuration.")
    ap.add_argument("config_file", nargs="?", help="Path to TLS/Nginx config file")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test or not args.config_file:
        run_self_test()
        return
    res = audit_tls_config(Path(args.config_file).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
