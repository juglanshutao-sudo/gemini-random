#!/usr/bin/env python3
"""Samba smb.conf security hardening auditor (V2 hardened with global inheritance)."""

import argparse
import json
import re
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



def _norm_key(k: str) -> str:
    return re.sub(r"\s+", " ", k.strip().lower())


def _is_yes(val: str) -> bool:
    return val.strip().lower() in ("yes", "true", "1", "on")


def _is_no(val: str) -> bool:
    return val.strip().lower() in ("no", "false", "0", "off")


def audit_smb_conf(text: str) -> List[Dict]:
    findings: List[Dict] = []
    # Join backslash line continuations while tracking starting line numbers
    logical_lines = []
    buf = ""
    start_ln = 1
    for lineno, raw in enumerate(text.splitlines(), 1):
        if not buf:
            start_ln = lineno
        if raw.rstrip().endswith("\\"):
            buf += raw.rstrip()[:-1] + " "
        else:
            logical_lines.append((start_ln, buf + raw))
            buf = ""
    if buf:
        logical_lines.append((start_ln, buf))

    sections: Dict[str, Dict[str, tuple]] = {"global": {}}
    cur_sec = "global"

    for lineno, raw in logical_lines:
        s = _strip_inline_comment(raw, markers=("#", ";"))
        if not s:
            continue
        m = re.match(r"^\[([^\]]+)\]$", s)
        if m:
            cur_sec = m.group(1).strip().lower()
            sections.setdefault(cur_sec, {})
            continue
        if "=" in s:
            k, v = s.split("=", 1)
            nk = _norm_key(k)
            val = v.strip()
            if nk == "include":
                findings.append({"rule_id": "SMB-INCLUDE-001", "severity": "LOW", "line": lineno, "message": f"External include '{val}' detected; audit included files separately."})
            sections[cur_sec][nk] = (lineno, val)

    g = sections.get("global", {})

    for proto_key in ("server min protocol", "client min protocol", "min protocol", "server max protocol"):
        if proto_key in g:
            ln, val = g[proto_key]
            if val.upper() in ("CORE", "COREPLUS", "LANMAN1", "LANMAN2", "NT1", "SMB1"):
                findings.append({"rule_id": "SMB-PROTO-001", "severity": "CRITICAL", "line": ln, "message": f"'{proto_key} = {val}' enables/caps legacy SMBv1 (EternalBlue/relay risk); require SMB2 or SMB3."})
    if not any(k in g for k in ("server min protocol", "min protocol")):
        findings.append({"rule_id": "SMB-PROTO-002", "severity": "MEDIUM", "line": 1, "message": "server min protocol not explicitly pinned to SMB2_10 or SMB3."})

    if "server signing" in g:
        ln, val = g["server signing"]
        if val.lower() in ("disabled", "no", "off", "0"):
            findings.append({"rule_id": "SMB-SIGN-001", "severity": "HIGH", "line": ln, "message": "server signing is disabled, exposing clients to SMB relay and MitM tampering."})
        elif val.lower() in ("auto", "default", "if_required"):
            findings.append({"rule_id": "SMB-SIGN-002", "severity": "MEDIUM", "line": ln, "message": f"server signing = {val} is not mandatory; enforce 'mandatory' against relay attacks."})
    else:
        findings.append({"rule_id": "SMB-SIGN-002", "severity": "MEDIUM", "line": 1, "message": "server signing not set to 'mandatory'; enforce signing against relay attacks."})

    if "smb encrypt" in g and _is_no(g["smb encrypt"][1]):
        findings.append({"rule_id": "SMB-ENC-001", "severity": "HIGH", "line": g["smb encrypt"][0], "message": "smb encrypt explicitly disabled; set 'smb encrypt = required' or 'desired'."})

    if "ntlm auth" in g and g["ntlm auth"][1].lower() in ("yes", "true", "1", "on", "all", "ntlmv1-permitted"):
        findings.append({"rule_id": "SMB-AUTH-001", "severity": "HIGH", "line": g["ntlm auth"][0], "message": f"ntlm auth = {g['ntlm auth'][1]} permits weak NTLMv1 authentication; use ntlmv2-only or disabled."})

    if "null passwords" in g and _is_yes(g["null passwords"][1]):
        findings.append({"rule_id": "SMB-AUTH-002", "severity": "CRITICAL", "line": g["null passwords"][0], "message": "null passwords = yes allows authentication with empty passwords."})
    if "encrypt passwords" in g and _is_no(g["encrypt passwords"][1]):
        findings.append({"rule_id": "SMB-AUTH-003", "severity": "CRITICAL", "line": g["encrypt passwords"][0], "message": "encrypt passwords = no allows cleartext password transmission."})
    if "lanman auth" in g and _is_yes(g["lanman auth"][1]):
        findings.append({"rule_id": "SMB-AUTH-004", "severity": "CRITICAL", "line": g["lanman auth"][0], "message": "lanman auth = yes enables trivially crackable LM password hashes."})
    if "restrict anonymous" in g and g["restrict anonymous"][1].strip() in ("0", "1"):
        findings.append({"rule_id": "SMB-AUTH-005", "severity": "MEDIUM", "line": g["restrict anonymous"][0], "message": f"restrict anonymous = {g['restrict anonymous'][1]} permits anonymous enumeration; set to 2."})

    if "map to guest" in g and g["map to guest"][1].lower() in ("bad user", "bad password"):
        findings.append({"rule_id": "SMB-GUEST-001", "severity": "MEDIUM", "line": g["map to guest"][0], "message": f"map to guest = {g['map to guest'][1]} maps unknown logins to guest account."})

    global_unix_ext_off = "unix extensions" in g and _is_no(g["unix extensions"][1])
    global_insecure_wide = "allow insecure wide links" in g and _is_yes(g["allow insecure wide links"][1])

    for sec, share_opts in sections.items():
        if sec == "global":
            continue
        # Merge global defaults with share overrides
        opts = dict(g)
        opts.update(share_opts)

        guest_ok = ("guest ok" in opts and _is_yes(opts["guest ok"][1])) or ("public" in opts and _is_yes(opts["public"][1]))
        writable = (
            ("writable" in opts and _is_yes(opts["writable"][1]))
            or ("writeable" in opts and _is_yes(opts["writeable"][1]))
            or ("read only" in opts and _is_no(opts["read only"][1]))
        )
        if guest_ok and writable:
            ln = opts.get("guest ok", opts.get("public"))[0]
            findings.append({"rule_id": "SMB-SHARE-001", "severity": "CRITICAL", "line": ln, "message": f"Share '[{sec}]' is both guest-accessible and writable."})
        elif guest_ok:
            ln = opts.get("guest ok", opts.get("public"))[0]
            findings.append({"rule_id": "SMB-SHARE-002", "severity": "HIGH", "line": ln, "message": f"Share '[{sec}]' allows unauthenticated guest access."})

        if "smb encrypt" in share_opts and _is_no(share_opts["smb encrypt"][1]):
            findings.append({"rule_id": "SMB-ENC-001", "severity": "HIGH", "line": share_opts["smb encrypt"][0], "message": f"Share '[{sec}]' disables smb encrypt."})

        if "wide links" in opts and _is_yes(opts["wide links"][1]):
            sev = "CRITICAL" if (global_unix_ext_off or global_insecure_wide) else "HIGH"
            findings.append({"rule_id": "SMB-LINK-001", "severity": sev, "line": opts["wide links"][0], "message": f"Share '[{sec}]' enables wide links (symlink escape outside share root)."})

        if "path" in share_opts and share_opts["path"][1].strip() == "/":
            findings.append({"rule_id": "SMB-PATH-001", "severity": "CRITICAL", "line": share_opts["path"][0], "message": f"Share '[{sec}]' exposes host root directory '/'."})
        if "force user" in share_opts and share_opts["force user"][1].strip().lower() == "root":
            findings.append({"rule_id": "SMB-PRIV-001", "severity": "CRITICAL", "line": share_opts["force user"][0], "message": f"Share '[{sec}]' forces all file operations as root."})

    return findings


if __name__ == "__main__":
    raise SystemExit(run_cli("smb-conf-auditor", audit_smb_conf))
