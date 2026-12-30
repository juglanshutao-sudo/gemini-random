"""Dovecot dovecot.conf IMAP/POP3 TLS & Auth Security Auditor V2."""
from __future__ import annotations
import re
import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

SEV_ORDER = {"NONE": 0, "INFO": 1, "LOW": 2, "MEDIUM": 3, "HIGH": 4, "CRITICAL": 5}
SARIF_LEVEL = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note", "INFO": "note"}
SARIF_SEC_SCORE = {"CRITICAL": "9.0", "HIGH": "7.5", "MEDIUM": "5.0", "LOW": "3.0", "INFO": "1.0"}


def strip_inline_comment(line: str, markers=("#",), preserve_hash_after_nonspace: bool = False) -> str:
    in_single = False
    in_double = False
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and (in_single or in_double):
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif not in_single and not in_double:
            for m in markers:
                if line.startswith(m, i):
                    if m == "#" and preserve_hash_after_nonspace and i > 0 and not line[i - 1].isspace():
                        continue
                    return line[:i].strip()
    return line.strip()


def to_sarif(tool_name: str, config_path: str, findings: List[Dict], rule_catalog: Dict[str, str]) -> Dict:
    rules_map = {}
    results = []
    uri = Path(config_path).as_posix()
    for f in findings:
        rid = f["rule_id"]
        sev = f["severity"]
        if rid not in rules_map:
            rules_map[rid] = {
                "id": rid,
                "shortDescription": {"text": rule_catalog.get(rid, f["message"])},
                "properties": {"security-severity": SARIF_SEC_SCORE.get(sev, "5.0")},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(sev, "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": uri},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "semanticVersion": "2.0.0", "rules": list(rules_map.values())}},
            "results": results,
        }],
    }


def cli_main(tool_name: str, audit_fn, rule_catalog: Dict[str, str], argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} - Static Security Configuration Auditor")
    parser.add_argument("config_file", help="Path to configuration file to audit")
    parser.add_argument("--format", choices=["json", "sarif", "text"], default="text")
    parser.add_argument("--fail-on", choices=["NONE", "INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"], default="HIGH")
    args = parser.parse_args(argv)
    p = Path(args.config_file)
    if not p.is_file():
        print(f"Error: file not found: {args.config_file}", file=sys.stderr)
        return 2
    text = p.read_text(encoding="utf-8", errors="replace")
    findings = audit_fn(text)
    if args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, args.config_file, findings, rule_catalog), indent=2))
    elif args.format == "json":
        print(json.dumps({"tool": tool_name, "file": args.config_file, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")
        if not findings:
            print("OK: no security findings.")
    thresh = SEV_ORDER[args.fail_on]
    if thresh > 0 and any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
        return 1
    return 0


RULE_CATALOG = {
    "DOVECOT-TLS-001": "TLS is disabled or set to an unrecognized non-enforcing value.",
    "DOVECOT-TLS-002": "TLS is optional rather than required.",
    "DOVECOT-TLS-003": "Weak or deprecated TLS protocol version allowed.",
    "DOVECOT-TLS-004": "Weak OpenSSL cipher suite permitted in ssl_cipher_list.",
    "DOVECOT-TLS-005": "TLS client certificate verification enabled without ssl_ca.",
    "DOVECOT-TLS-006": "Missing ssl_cert or ssl_key while TLS is active.",
    "DOVECOT-AUTH-001": "Plaintext authentication allowed over unencrypted channels.",
    "DOVECOT-AUTH-002": "Legacy or unauthenticated auth mechanism enabled.",
    "DOVECOT-AUTH-003": "Password scheme requires plaintext storage (CRAM-MD5/DIGEST-MD5).",
    "DOVECOT-AUTH-004": "Verbose password logging exposes plaintext credentials in logs.",
    "DOVECOT-NET-001": "Plaintext IMAP/POP3 listener port exposed without mandatory TLS.",
}


def _strip_outer_quotes(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1].strip()
    return v


def _parse_dovecot_kv(text: str):
    """Parse Dovecot key=value entries handling single-line { ... } blocks and nested blocks."""
    entries = []
    block_stack: List[str] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = strip_inline_comment(raw, ("#",))
        if not line:
            continue
        # Handle single-line block: e.g. `protocol imap { ssl = no }`
        m_single = re.match(r"^([^{}]+)\{(.*)\}\s*$", line)
        if m_single:
            hdr = m_single.group(1).strip()
            inner = m_single.group(2).strip()
            for stmt in inner.split(";"):
                stmt = stmt.strip()
                if "=" in stmt:
                    k, v = stmt.split("=", 1)
                    entries.append((lineno, block_stack + [hdr], k.strip().lower(), _strip_outer_quotes(v)))
            continue
        if line.endswith("{"):
            block_stack.append(line[:-1].strip())
            continue
        if line == "}":
            if block_stack:
                block_stack.pop()
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            entries.append((lineno, list(block_stack), k.strip().lower(), _strip_outer_quotes(v)))
    return entries


def audit_dovecot_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    entries = _parse_dovecot_kv(text)
    seen_keys = set()
    ssl_mode = "yes"
    has_ssl_cert = False
    has_ssl_key = False
    has_ssl_ca = False
    has_includes = bool(re.search(r"^\s*!include(_try)?\s+", text, re.M))
    verify_client_line = None
    plaintext_ports = []

    for lineno, blocks, k, v in entries:
        seen_keys.add(k)
        vlow = v.lower()
        if k == "ssl":
            if not blocks:
                ssl_mode = vlow
            if vlow in ("no", "false", "0", "off", "disabled"):
                findings.append({"rule_id": "DOVECOT-TLS-001", "severity": "CRITICAL", "line": lineno,
                                 "message": f"TLS disabled (ssl = {v}); enforce 'ssl = required'."})
            elif vlow == "yes":
                findings.append({"rule_id": "DOVECOT-TLS-002", "severity": "HIGH", "line": lineno,
                                 "message": "TLS is optional ('ssl = yes'); set 'ssl = required' to prevent STARTTLS downgrade."})
            elif vlow != "required":
                findings.append({"rule_id": "DOVECOT-TLS-001", "severity": "HIGH", "line": lineno,
                                 "message": f"Unrecognized ssl value ('{v}'); explicitly set 'ssl = required'."})
        elif k == "disable_plaintext_auth":
            if vlow in ("no", "false", "0"):
                findings.append({"rule_id": "DOVECOT-AUTH-001", "severity": "CRITICAL", "line": lineno,
                                 "message": "Plaintext authentication allowed over unencrypted links (disable_plaintext_auth = no)."})
        elif k == "auth_verbose_passwords":
            if vlow not in ("no", "false", "0"):
                findings.append({"rule_id": "DOVECOT-AUTH-004", "severity": "HIGH", "line": lineno,
                                 "message": f"auth_verbose_passwords = {v} may log plaintext passwords."})
        elif k in ("ssl_min_protocol", "ssl_protocols"):
            # Tokenize individually so '!SSLv2 TLSv1' does NOT suppress TLSv1 detection
            tokens = [t.strip() for t in re.split(r"[\s,]+", vlow) if t.strip()]
            weak_proto = []
            for t in tokens:
                if t.startswith("!") or t.startswith("-"):
                    continue
                if re.fullmatch(r"(sslv2|sslv3|tlsv1(?:\.0)?|tlsv1\.1|all)", t):
                    weak_proto.append(t)
            if weak_proto:
                findings.append({"rule_id": "DOVECOT-TLS-003", "severity": "HIGH", "line": lineno,
                                 "message": f"Weak TLS protocol allowed in {k} ({', '.join(weak_proto)}); require TLSv1.2+."})
        elif k == "ssl_cipher_list":
            # Split across OpenSSL delimiters (:, +, ,, whitespace)
            tokens = [t.strip() for t in re.split(r"[:+,\s]+", v) if t.strip()]
            weak = [
                t for t in tokens
                if not t.startswith("!") and not t.startswith("-")
                and re.search(r"(^ALL$|NULL|aNULL|eNULL|EXPORT|DES|3DES|RC4|MD5|LOW|ADH|AECDH|SEED|IDEA)", t, re.I)
            ]
            if weak:
                findings.append({"rule_id": "DOVECOT-TLS-004", "severity": "HIGH", "line": lineno,
                                 "message": f"Weak OpenSSL cipher tokens in ssl_cipher_list: {', '.join(weak)}."})
        elif k == "auth_mechanisms":
            mechs = set(vlow.split())
            bad_mechs = mechs.intersection({"anonymous", "apop", "rpa"})
            if bad_mechs:
                findings.append({"rule_id": "DOVECOT-AUTH-002", "severity": "HIGH", "line": lineno,
                                 "message": f"Legacy/unauthenticated auth_mechanisms enabled: {', '.join(sorted(bad_mechs))}."})
            if mechs.intersection({"cram-md5", "digest-md5"}):
                findings.append({"rule_id": "DOVECOT-AUTH-003", "severity": "MEDIUM", "line": lineno,
                                 "message": "CRAM-MD5/DIGEST-MD5 requires plaintext password storage in passdb."})
        elif k == "ssl_cert":
            has_ssl_cert = True
        elif k == "ssl_key":
            has_ssl_key = True
        elif k == "ssl_ca":
            has_ssl_ca = True
        elif k == "ssl_verify_client_cert" and vlow in ("yes", "true", "1"):
            verify_client_line = lineno
        elif k == "port" and v in ("143", "110"):
            if any("inet_listener imap" in b.lower() or "inet_listener pop3" in b.lower() for b in blocks):
                plaintext_ports.append((lineno, v))

    # Correlate plaintext ports with top-level ssl_mode (no false positive when ssl = required)
    if ssl_mode != "required":
        for lineno, port in plaintext_ports:
            findings.append({"rule_id": "DOVECOT-NET-001", "severity": "MEDIUM", "line": lineno,
                             "message": f"Plaintext listener port {port} exposed while ssl != required."})

    if verify_client_line is not None and not has_ssl_ca:
        findings.append({"rule_id": "DOVECOT-TLS-005", "severity": "HIGH", "line": verify_client_line,
                         "message": "ssl_verify_client_cert = yes without ssl_ca configured."})

    if ssl_mode in ("yes", "required") and not has_includes and (not has_ssl_cert or not has_ssl_key):
        findings.append({"rule_id": "DOVECOT-TLS-006", "severity": "HIGH", "line": 1,
                         "message": "TLS enabled/required but ssl_cert or ssl_key is missing."})

    return findings


def main(argv=None) -> int:
    return cli_main("dovecot-conf-security-auditor", audit_dovecot_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
