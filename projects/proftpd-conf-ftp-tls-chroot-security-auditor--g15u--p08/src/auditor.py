"""ProFTPD proftpd.conf FTP TLS & Chroot Security Auditor V2 (scope-aware, negated protocol FP fixed)."""
from __future__ import annotations
import posixpath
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
    "PROFTPD-CHROOT-001": "DefaultRoot chroot jail missing.",
    "PROFTPD-CHROOT-002": "DefaultRoot points to filesystem root '/'.",
    "PROFTPD-AUTH-001": "RootLogin enabled on FTP service.",
    "PROFTPD-ANON-001": "Anonymous FTP allows write or destructive operations.",
    "PROFTPD-TLS-001": "TLSRequired does not enforce encryption on both control and data channels.",
    "PROFTPD-TLS-002": "Weak TLS protocol version enabled in TLSProtocol.",
    "PROFTPD-TLS-003": "Weak cipher suite enabled in TLSCipherSuite.",
    "PROFTPD-TLS-004": "TLSEngine is missing or disabled.",
    "PROFTPD-TLS-005": "TLSOptions NoSessionReuseRequired weakens FTPS data-channel protection.",
}


def audit_proftpd_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    block_stack: List[str] = []
    write_limit_depth = 0

    # Track per-scope state ("global" + each VirtualHost)
    scopes = {"global": {"default_root": False, "tls_engine": None, "tls_required": None, "line": 1}}
    cur_scope = "global"
    vh_count = 0

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = strip_inline_comment(raw, ("#",))
        if not line:
            continue
        low = line.lower()

        if low.startswith("<virtualhost"):
            vh_count += 1
            cur_scope = f"vhost_{vh_count}"
            scopes[cur_scope] = {"default_root": False, "tls_engine": None, "tls_required": None, "line": lineno}
            block_stack.append("virtualhost")
            continue
        if low.startswith("</virtualhost"):
            if block_stack and block_stack[-1] == "virtualhost":
                block_stack.pop()
            cur_scope = "global"
            continue
        if low.startswith("<anonymous"):
            block_stack.append("anonymous")
            continue
        if low.startswith("</anonymous"):
            if block_stack and block_stack[-1] == "anonymous":
                block_stack.pop()
            continue
        if re.match(r"^<limit\s+.*\b(all|write|stor|appe|dele|mkd|rmd|rnfr|rnto|site_chmod|dirs)\b", low):
            write_limit_depth += 1
            block_stack.append("write_limit")
            continue
        if low.startswith("<limit"):
            block_stack.append("limit")
            continue
        if low.startswith("</limit"):
            if block_stack:
                popped = block_stack.pop()
                if popped == "write_limit" and write_limit_depth > 0:
                    write_limit_depth -= 1
            continue

        if "anonymous" in block_stack and write_limit_depth > 0 and re.match(r"^allowall\b", low):
            findings.append({"rule_id": "PROFTPD-ANON-001", "severity": "CRITICAL", "line": lineno,
                             "message": "Anonymous FTP allows write/ALL operations (AllowAll inside <Limit>)."})
            continue

        parts = line.split(None, 1)
        if len(parts) < 2:
            continue
        key, val = parts[0].lower(), parts[1].strip().strip('"').strip("'")
        vlow = val.lower()

        if key == "defaultroot":
            scopes[cur_scope]["default_root"] = True
            root_path = val.split()[0]
            norm_root = posixpath.normpath(root_path) if root_path.startswith("/") else root_path
            if norm_root in ("/", "/*"):
                findings.append({"rule_id": "PROFTPD-CHROOT-002", "severity": "HIGH", "line": lineno,
                                 "message": f"DefaultRoot set to filesystem root ({val}); chroot jail ineffective."})
        elif key == "rootlogin" and vlow in ("on", "yes", "true", "1"):
            findings.append({"rule_id": "PROFTPD-AUTH-001", "severity": "CRITICAL", "line": lineno,
                             "message": "RootLogin on allows direct root FTP authentication."})
        elif key == "tlsengine":
            scopes[cur_scope]["tls_engine"] = (vlow in ("on", "yes", "true", "1"), lineno)
        elif key == "tlsrequired":
            scopes[cur_scope]["tls_required"] = (vlow, lineno)
            if vlow not in ("on", "yes", "true", "1", "auth+data", "ctrl+data"):
                findings.append({"rule_id": "PROFTPD-TLS-001", "severity": "HIGH", "line": lineno,
                                 "message": f"TLSRequired {val} does not enforce TLS on both control and data channels."})
        elif key == "tlsprotocol":
            # Tokenize and ignore '-SSLv2'/'-TLSv1' exclusions to prevent false positives on hardened configs
            tokens = [t.strip() for t in re.split(r"[\s,]+", vlow) if t.strip()]
            weak_p = [
                t for t in tokens
                if not t.startswith("-") and not t.startswith("!")
                and re.fullmatch(r"(sslv2|sslv3|tlsv1(?:\.0)?|tlsv1\.1)", t)
            ]
            if weak_p:
                findings.append({"rule_id": "PROFTPD-TLS-002", "severity": "HIGH", "line": lineno,
                                 "message": f"Weak TLSProtocol enabled ({', '.join(weak_p)}); restrict to TLSv1.2 TLSv1.3."})
        elif key == "tlsciphersuite":
            tokens = [t.strip() for t in re.split(r"[:+,\s]+", val) if t.strip()]
            weak = [
                t for t in tokens
                if not t.startswith("!") and not t.startswith("-")
                and re.search(r"(^ALL$|NULL|aNULL|eNULL|MD5|RC4|DES|3DES|EXPORT|LOW|ADH|AECDH|SEED|IDEA)", t, re.I)
            ]
            if weak:
                findings.append({"rule_id": "PROFTPD-TLS-003", "severity": "HIGH", "line": lineno,
                                 "message": f"Weak TLSCipherSuite tokens: {', '.join(weak)}."})
        elif key == "tlsoptions" and "nosessionreuserequired" in vlow:
            findings.append({"rule_id": "PROFTPD-TLS-005", "severity": "MEDIUM", "line": lineno,
                             "message": "TLSOptions NoSessionReuseRequired weakens FTPS data-channel session binding."})

    # Evaluate effective scope security (global + each VirtualHost inheriting from global)
    g = scopes["global"]
    if not g["default_root"]:
        findings.append({"rule_id": "PROFTPD-CHROOT-001", "severity": "HIGH", "line": 1,
                         "message": "DefaultRoot directive missing; FTP users are not chroot-jailed."})
    if g["tls_engine"] is None or not g["tls_engine"][0]:
        ln = g["tls_engine"][1] if g["tls_engine"] is not None else 1
        findings.append({"rule_id": "PROFTPD-TLS-004", "severity": "HIGH", "line": ln,
                         "message": "TLSEngine on missing or disabled in global scope; FTP traffic may be plaintext."})
    elif g["tls_required"] is None:
        findings.append({"rule_id": "PROFTPD-TLS-001", "severity": "HIGH", "line": g["tls_engine"][1],
                         "message": "TLSEngine is on without TLSRequired on."})

    for sname, st in scopes.items():
        if sname == "global":
            continue
        if st["tls_engine"] is not None and not st["tls_engine"][0]:
            findings.append({"rule_id": "PROFTPD-TLS-004", "severity": "HIGH", "line": st["tls_engine"][1],
                             "message": f"TLSEngine disabled inside <VirtualHost> (line {st['line']})."})

    return findings


def main(argv=None) -> int:
    return cli_main("proftpd-conf-security-auditor", audit_proftpd_conf, RULE_CATALOG, argv)


if __name__ == "__main__":
    raise SystemExit(main())
