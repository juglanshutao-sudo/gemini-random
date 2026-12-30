#!/usr/bin/env python3
"""vsftpd.conf FTP/FTPS security configuration auditor (V2 hardened)."""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List


SEV_ORDER = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SARIF_LEVEL = {"LOW": "note", "MEDIUM": "warning", "HIGH": "error", "CRITICAL": "error"}


def _strip_inline_comment(line: str, markers=("#",)) -> str:
    in_q = None
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if in_q:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == in_q:
                in_q = None
        else:
            if ch in ("'", '"'):
                in_q = ch
            else:
                for m in markers:
                    if line.startswith(m, i):
                        return line[:i].strip()
        i += 1
    return line.strip()


def to_sarif(tool_name: str, findings: list, filepath: str) -> dict:
    rules = {}
    results = []
    for f in findings:
        rid = f["rule_id"]
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["message"]},
                "properties": {"severity": f["severity"]},
            }
        results.append({
            "ruleId": rid,
            "level": SARIF_LEVEL.get(f["severity"], "warning"),
            "message": {"text": f["message"]},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": filepath},
                    "region": {"startLine": max(1, int(f.get("line", 1)))},
                }
            }],
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": tool_name, "version": "2.0.0", "rules": list(rules.values())}},
            "results": results,
        }],
    }


def run_cli(tool_name: str, audit_fn, argv=None) -> int:
    parser = argparse.ArgumentParser(description=f"{tool_name} security configuration auditor")
    parser.add_argument("config_file", help="Path to configuration file to audit")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"], default=None)
    args = parser.parse_args(argv)
    p = Path(args.config_file)
    if not p.is_file():
        print(f"Error: file not found: {args.config_file}", file=sys.stderr)
        return 2
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        findings = audit_fn(text)
    except Exception as exc:
        print(f"Error parsing {args.config_file}: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps({"file": str(p), "findings": findings}, indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(tool_name, findings, str(p)), indent=2))
    else:
        if not findings:
            print(f"[OK] {p}: no security issues detected.")
        for f in findings:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}): {f['message']}")

    if args.fail_on:
        thresh = SEV_ORDER[args.fail_on]
        if any(SEV_ORDER.get(f["severity"], 0) >= thresh for f in findings):
            return 1
    return 0


WEAK_CIPHER_TOKENS = {"ALL", "DEFAULT", "LOW", "MEDIUM", "3DES", "DES", "RC4", "MD5", "NULL", "EXPORT", "ADH", "AECDH", "ENULL", "ANULL", "CBC", "SHA1"}


def _is_yes(val: str) -> bool:
    return val.strip().upper() in ("YES", "TRUE", "1")


def _is_no(val: str) -> bool:
    return val.strip().upper() in ("NO", "FALSE", "0")


def audit_vsftpd(text: str) -> List[Dict]:
    findings: List[Dict] = []
    cfg: Dict[str, tuple] = {}

    for lineno, raw in enumerate(text.splitlines(), 1):
        s = _strip_inline_comment(raw, markers=("#",))
        if not s or "=" not in s:
            continue
        k, v = s.split("=", 1)
        key = k.strip().lower()
        val = v.strip()
        if key in cfg and cfg[key][1].upper() != val.upper():
            findings.append({"rule_id": "VSFTPD-DUP-001", "severity": "LOW", "line": lineno, "message": f"Conflicting duplicate directive '{key}' overrides earlier line {cfg[key][0]}."})
        cfg[key] = (lineno, val)

    if "anonymous_enable" in cfg and _is_yes(cfg["anonymous_enable"][1]):
        findings.append({"rule_id": "VSFTPD-ANON-001", "severity": "CRITICAL", "line": cfg["anonymous_enable"][0], "message": "anonymous_enable=YES permits unauthenticated FTP access."})
    for anon_w in ("anon_upload_enable", "anon_mkdir_write_enable", "anon_other_write_enable"):
        if anon_w in cfg and _is_yes(cfg[anon_w][1]):
            findings.append({"rule_id": "VSFTPD-ANON-002", "severity": "CRITICAL", "line": cfg[anon_w][0], "message": f"{anon_w}=YES allows unauthenticated filesystem modifications."})
    if "allow_anon_ssl" in cfg and _is_yes(cfg["allow_anon_ssl"][1]):
        findings.append({"rule_id": "VSFTPD-ANON-003", "severity": "MEDIUM", "line": cfg["allow_anon_ssl"][0], "message": "allow_anon_ssl=YES allows anonymous SSL sessions."})

    ssl_on = "ssl_enable" in cfg and _is_yes(cfg["ssl_enable"][1])
    if not ssl_on:
        ln = cfg["ssl_enable"][0] if "ssl_enable" in cfg else 1
        findings.append({"rule_id": "VSFTPD-TLS-001", "severity": "CRITICAL", "line": ln, "message": "ssl_enable is not YES; FTP credentials and data are transmitted in cleartext."})
    else:
        for opt in ("force_local_logins_ssl", "force_local_data_ssl"):
            if opt not in cfg or _is_no(cfg[opt][1]):
                ln = cfg[opt][0] if opt in cfg else cfg["ssl_enable"][0]
                findings.append({"rule_id": "VSFTPD-TLS-002", "severity": "HIGH", "line": ln, "message": f"{opt} is not YES; local users can fall back to plaintext FTP."})
        if "require_ssl_reuse" in cfg and _is_no(cfg["require_ssl_reuse"][1]):
            findings.append({"rule_id": "VSFTPD-TLS-005", "severity": "HIGH", "line": cfg["require_ssl_reuse"][0], "message": "require_ssl_reuse=NO allows TLS data-channel session hijacking."})

    for old_proto in ("ssl_sslv2", "ssl_sslv3"):
        if old_proto in cfg and _is_yes(cfg[old_proto][1]):
            findings.append({"rule_id": "VSFTPD-TLS-003", "severity": "CRITICAL", "line": cfg[old_proto][0], "message": f"Broken protocol {old_proto}=YES enabled."})
    for dep_proto in ("ssl_tlsv1", "ssl_tlsv1_1"):
        if dep_proto in cfg and _is_yes(cfg[dep_proto][1]):
            findings.append({"rule_id": "VSFTPD-TLS-006", "severity": "HIGH", "line": cfg[dep_proto][0], "message": f"Deprecated protocol {dep_proto}=YES enabled; require TLSv1.2+."})

    if "ssl_ciphers" in cfg:
        ln, ciph = cfg["ssl_ciphers"]
        pos_tokens = [t.strip().upper() for t in ciph.split(":") if t.strip() and not t.strip().startswith("!")]
        bad_found = []
        for t in pos_tokens:
            if t in WEAK_CIPHER_TOKENS or any(w in t.split("-") for w in ("RC4", "DES", "3DES", "MD5", "NULL", "EXPORT", "CBC", "SHA1")):
                bad_found.append(t)
        if bad_found:
            findings.append({"rule_id": "VSFTPD-TLS-004", "severity": "HIGH", "line": ln, "message": f"Weak positive ssl_ciphers token(s) {', '.join(bad_found)}; restrict to HIGH:!aNULL:!MD5:!RC4."})

    if "chroot_local_user" not in cfg or _is_no(cfg["chroot_local_user"][1]):
        ln = cfg["chroot_local_user"][0] if "chroot_local_user" in cfg else 1
        findings.append({"rule_id": "VSFTPD-CHROOT-001", "severity": "HIGH", "line": ln, "message": "chroot_local_user is not YES; authenticated users can browse the host filesystem."})
    if "allow_writeable_chroot" in cfg and _is_yes(cfg["allow_writeable_chroot"][1]):
        findings.append({"rule_id": "VSFTPD-CHROOT-002", "severity": "MEDIUM", "line": cfg["allow_writeable_chroot"][0], "message": "allow_writeable_chroot=YES weakens chroot containment (writable root risk)."})

    for root_k in ("local_root", "anon_root"):
        if root_k in cfg and cfg[root_k][1].strip() == "/":
            findings.append({"rule_id": "VSFTPD-ROOT-001", "severity": "CRITICAL", "line": cfg[root_k][0], "message": f"{root_k}=/ exposes the entire host root filesystem."})

    if "port_promiscuous" in cfg and _is_yes(cfg["port_promiscuous"][1]):
        findings.append({"rule_id": "VSFTPD-NET-001", "severity": "HIGH", "line": cfg["port_promiscuous"][0], "message": "port_promiscuous=YES enables FTP bounce attacks."})
    if "seccomp_sandbox" in cfg and _is_no(cfg["seccomp_sandbox"][1]):
        findings.append({"rule_id": "VSFTPD-SANDBOX-001", "severity": "HIGH", "line": cfg["seccomp_sandbox"][0], "message": "seccomp_sandbox=NO disables kernel syscall sandboxing."})
    if "pasv_enable" in cfg and _is_yes(cfg["pasv_enable"][1]) and ("pasv_min_port" not in cfg or "pasv_max_port" not in cfg):
        findings.append({"rule_id": "VSFTPD-NET-002", "severity": "LOW", "line": cfg["pasv_enable"][0], "message": "pasv_enable=YES without explicit pasv_min_port/pasv_max_port bounds."})

    if "xferlog_enable" not in cfg or _is_no(cfg["xferlog_enable"][1]):
        ln = cfg["xferlog_enable"][0] if "xferlog_enable" in cfg else 1
        findings.append({"rule_id": "VSFTPD-LOG-001", "severity": "LOW", "line": ln, "message": "xferlog_enable is not YES; file transfers are not audited."})

    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("vsftpd-auditor", audit_vsftpd))
