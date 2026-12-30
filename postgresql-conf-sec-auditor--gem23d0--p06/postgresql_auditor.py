#!/usr/bin/env python3
"""PostgreSQL postgresql.conf Security Hardening Auditor CLI (V3 hardened)."""
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from typing import Dict, List, Set, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


WEAK_CIPHER_TOKENS = {"RC4", "MD5", "DES", "3DES", "NULL", "EXPORT", "ANULL", "ENULL", "LOW"}


def strip_inline_comment(line: str) -> str:
    in_sq = False
    out = []
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "'":
            if in_sq and i + 1 < len(line) and line[i + 1] == "'":
                out.append("''")
                i += 2
                continue
            in_sq = not in_sq
            out.append(ch)
        elif ch == "#" and not in_sq:
            break
        else:
            out.append(ch)
        i += 1
    return "".join(out).strip()


def parse_postgresql_conf(text: str) -> Dict[str, Tuple[str, int]]:
    cfg: Dict[str, Tuple[str, int]] = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = strip_inline_comment(raw)
        if not line:
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_.]*)\s*(?:=|\s)\s*(.+)$", line)
        if not m:
            continue
        k = m.group(1).lower()
        v = m.group(2).strip()
        if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
            v = v[1:-1].replace("''", "'")
        cfg[k] = (v, lineno)
    return cfg


def is_on(val: str) -> bool:
    return val.strip().lower() in ("on", "true", "yes", "1")


def find_enabled_weak_ciphers(cipher_str: str) -> List[str]:
    """Token-order-aware OpenSSL cipher string analyzer (case-insensitive)."""
    enabled: Set[str] = set()
    permanently_disabled: Set[str] = set()
    for raw_tok in re.split(r"[:,\s]+", cipher_str.strip()):
        if not raw_tok:
            continue
        op = ""
        tok = raw_tok
        if tok[0] in ("!", "-", "+"):
            op = tok[0]
            tok = tok[1:]
        norm = tok.upper()
        if norm not in WEAK_CIPHER_TOKENS:
            continue
        if op == "!":
            permanently_disabled.add(norm)
            enabled.discard(norm)
        elif op == "-":
            enabled.discard(norm)
        else:
            # Bare token or '+' re-enables unless permanently '!' excluded earlier;
            # flag '+3DES' even after '!3DES' if explicitly requested as weak token unless excluded later.
            if norm not in permanently_disabled or op == "+":
                enabled.add(norm)
    return sorted(enabled)


def audit_postgresql(text: str) -> List[Finding]:
    cfg = parse_postgresql_conf(text)
    findings: List[Finding] = []

    ssl_val, ln_ssl = cfg.get("ssl", ("off", 0))
    ssl_enabled = is_on(ssl_val)
    if not ssl_enabled:
        findings.append(Finding("PGC-001", "CRITICAL", ln_ssl, "TLS encryption is disabled (ssl = off/missing).", "Set ssl = on with valid ssl_cert_file and ssl_key_file."))
    else:
        min_proto, ln_p = cfg.get("ssl_min_protocol_version", ("TLSv1.2", 0))
        if min_proto.upper() in ("SSLV2", "SSLV3", "TLSV1", "TLSV1.0", "TLSV1.1"):
            findings.append(Finding("PGC-002", "HIGH", ln_p, f"Weak ssl_min_protocol_version = '{min_proto}'.", "Set ssl_min_protocol_version = 'TLSv1.2' or 'TLSv1.3'."))
        ciphers, ln_c = cfg.get("ssl_ciphers", ("HIGH:MEDIUM:+3DES:!aNULL", 0))
        weak_found = find_enabled_weak_ciphers(ciphers)
        if weak_found:
            findings.append(Finding("PGC-003", "MEDIUM", ln_c, f"Weak cipher tokens enabled in ssl_ciphers='{ciphers}': {', '.join(weak_found)}.", "Use HIGH:!aNULL:!MD5:!3DES:!RC4."))

    pw_enc, ln_pw = cfg.get("password_encryption", ("scram-sha-256", 0))
    if pw_enc.lower() in ("md5", "plain", "off", "false"):
        findings.append(Finding("PGC-004", "HIGH", ln_pw, f"Legacy password_encryption = '{pw_enc}' is vulnerable to offline cracking/replay.", "Set password_encryption = 'scram-sha-256'."))

    listen, ln_l = cfg.get("listen_addresses", ("localhost", 0))
    if any(w in listen for w in ("*", "0.0.0.0", "::")) and not ssl_enabled:
        findings.append(Finding("PGC-005", "HIGH", ln_l, f"listen_addresses = '{listen}' exposes PostgreSQL broadly without TLS.", "Bind to specific private interfaces and enable ssl = on."))

    row_sec, ln_r = cfg.get("row_security", ("on", 0))
    if not is_on(row_sec):
        findings.append(Finding("PGC-006", "HIGH", ln_r, "Row-Level Security is disabled (row_security = off).", "Set row_security = on."))

    lc, ln_lc = cfg.get("log_connections", ("off", 0))
    ld, ln_ld = cfg.get("log_disconnections", ("off", 0))
    if not is_on(lc) or not is_on(ld):
        findings.append(Finding("PGC-007", "MEDIUM", ln_lc or ln_ld, "Connection/disconnection audit logging is disabled.", "Set log_connections = on and log_disconnections = on."))

    l_stmt, ln_ls = cfg.get("log_statement", ("none", 0))
    if l_stmt.lower() == "none":
        findings.append(Finding("PGC-008", "LOW", ln_ls, "DDL/statement audit logging is disabled (log_statement = 'none').", "Set log_statement = 'ddl' or 'mod'."))

    return findings


def run_self_test() -> None:
    good_base = """
listen_addresses = '127.0.0.1'
ssl = on
ssl_min_protocol_version = 'TLSv1.3'
ssl_ciphers = 'HIGH:+3DES:!3des:!aNULL'
password_encryption = 'scram-sha-256'
row_security = on
log_connections = on
log_disconnections = on
log_statement = 'ddl'
"""
    assert len(audit_postgresql(good_base)) == 0
    # Adversarial V3 checks from Reviewer #2
    assert any(f.rule_id == "PGC-003" for f in audit_postgresql(good_base.replace("HIGH:+3DES:!3des:!aNULL", "RC4:MD5:EXPORT:NULL:!3DES")))
    assert any(f.rule_id == "PGC-003" for f in audit_postgresql(good_base.replace("HIGH:+3DES:!3des:!aNULL", "!3DES:+3DES")))
    assert any(f.rule_id == "PGC-002" for f in audit_postgresql(good_base.replace("TLSv1.3", "SSLv2")))
    assert any(f.rule_id == "PGC-004" for f in audit_postgresql(good_base.replace("scram-sha-256", "plain")))
    print("PASS postgresql_auditor V3 self-test: cipher negation order, SSLv2, plain auth & good_conf verified.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit postgresql.conf for security hardening.")
    ap.add_argument("file", nargs="?", help="Path to postgresql.conf")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.file:
        ap.error("Provide a postgresql.conf path or --self-test")
    with open(args.file, encoding="utf-8") as fh:
        findings = audit_postgresql(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if (args.strict and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
