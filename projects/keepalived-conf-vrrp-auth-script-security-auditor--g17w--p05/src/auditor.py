"""Offline Keepalived keepalived.conf Security Auditor (V2 Red-Team Hardened)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

RULE_CATALOG = {
    "KEEPALIVED-SCRIPT-001": "VRRP/notify scripts configured without global_defs enable_script_security.",
    "KEEPALIVED-SCRIPT-002": "script_user or per-script user runs as root/0.",
    "KEEPALIVED-SCRIPT-003": "Executable script path resides in world-writable (/tmp, /var/tmp, /dev/shm) or relative directory.",
    "KEEPALIVED-AUTH-001": "Weak/default/short VRRP PASS auth_pass configured.",
    "KEEPALIVED-NET-001": "vrrp_instance lacks unicast_peer (multicast VRRP spoofing exposure).",
    "KEEPALIVED-STRICT-001": "global_defs lacks vrrp_strict enforcement.",
}

WEAK_PASSWORDS = {"1111", "0000", "1234", "123456", "password", "keepalived", "secret", "admin", "pass", "test", "vrrp"}
SCRIPT_DIRECTIVES = re.compile(
    r"^\s*(script|notify|notify_master|notify_backup|notify_fault|notify_stop|notify_deleted|notify_master_rx_lower_pri|notify_fifo_script|misc_path)\s+(.+)$",
    re.IGNORECASE,
)


def _strip_comment(line: str) -> str:
    in_q = None
    out = []
    for i, ch in enumerate(line):
        if ch in ('"', "'"):
            if in_q is None:
                in_q = ch
            elif in_q == ch:
                in_q = None
            out.append(ch)
        elif ch in ("#", "!") and in_q is None and (i == 0 or line[i - 1].isspace()):
            break
        else:
            out.append(ch)
    return "".join(out).strip()


def _extract_blocks(lines: List[Tuple[int, str]], keyword: str) -> List[Tuple[int, str, List[Tuple[int, str]]]]:
    """Extract top-level or balanced { ... } blocks matching keyword."""
    blocks = []
    i = 0
    pat = re.compile(rf"^\s*{keyword}\b([^{{}}]*)(?:\{{)?\s*$", re.IGNORECASE)
    while i < len(lines):
        ln, txt = lines[i]
        m = pat.match(txt)
        if m and ("{" in txt or (i + 1 < len(lines) and lines[i + 1][1].startswith("{"))):
            name = m.group(1).strip().rstrip("{").strip()
            depth = txt.count("{") - txt.count("}")
            body: List[Tuple[int, str]] = []
            j = i + 1
            while j < len(lines) and (depth > 0 or (j == i + 1 and "{" in lines[j][1])):
                bln, btxt = lines[j]
                depth += btxt.count("{") - btxt.count("}")
                body.append((bln, btxt))
                j += 1
                if depth <= 0:
                    break
            blocks.append((ln, name, body))
            i = j
        else:
            i += 1
    return blocks


def audit_keepalived_conf(text: str) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    clean: List[Tuple[int, str]] = []
    for idx, raw in enumerate(text.splitlines(), 1):
        c = _strip_comment(raw)
        if c:
            clean.append((idx, c))

    global_blocks = _extract_blocks(clean, "global_defs")
    has_script_sec = False
    has_vrrp_strict = False
    for gln, _, gbody in global_blocks:
        for bln, btxt in gbody:
            toks = btxt.split()
            if not toks:
                continue
            k = toks[0].lower()
            if k == "enable_script_security":
                has_script_sec = True
            elif k == "vrrp_strict":
                has_vrrp_strict = True
            elif k == "script_user" and len(toks) >= 2:
                user_tok = toks[1].strip('"\'').split(":")[0].lower()
                if user_tok in ("root", "0"):
                    findings.append({
                        "rule_id": "KEEPALIVED-SCRIPT-002",
                        "severity": "CRITICAL",
                        "line": bln,
                        "message": f"global_defs script_user '{toks[1]}' executes scripts as root/UID 0.",
                    })

    # Scan all script directives across entire config & per-script user overrides
    has_any_script = False
    for ln, txt in clean:
        m = SCRIPT_DIRECTIVES.match(txt)
        if m:
            has_any_script = True
            path_tok = m.group(2).strip().split()[0].strip('"\'')
            if path_tok.startswith(("/tmp/", "/var/tmp/", "/dev/shm/")) or not path_tok.startswith("/"):
                findings.append({
                    "rule_id": "KEEPALIVED-SCRIPT-003",
                    "severity": "HIGH",
                    "line": ln,
                    "message": f"Script path '{path_tok}' is world-writable or relative; use root-owned /usr/local/libexec/.",
                })

    for sln, sname, sbody in _extract_blocks(clean, "vrrp_script"):
        for bln, btxt in sbody:
            toks = btxt.split()
            if len(toks) >= 2 and toks[0].lower() == "user":
                u = toks[1].strip('"\'').split(":")[0].lower()
                if u in ("root", "0"):
                    findings.append({
                        "rule_id": "KEEPALIVED-SCRIPT-002",
                        "severity": "CRITICAL",
                        "line": bln,
                        "message": f"vrrp_script '{sname}' overrides user to root/0.",
                    })

    if has_any_script and not has_script_sec:
        findings.append({
            "rule_id": "KEEPALIVED-SCRIPT-001",
            "severity": "HIGH",
            "line": 1,
            "message": "Executable scripts configured without 'enable_script_security' inside global_defs.",
        })

    # Check VRRP instances with balanced braces (no nested-brace truncation!)
    vrrp_blocks = _extract_blocks(clean, "vrrp_instance")
    for vln, vname, vbody in vrrp_blocks:
        body_text = "\n".join(b for _, b in vbody)
        if not re.search(r"\bunicast_peer\b", body_text, re.IGNORECASE):
            findings.append({
                "rule_id": "KEEPALIVED-NET-001",
                "severity": "MEDIUM",
                "line": vln,
                "message": f"vrrp_instance '{vname}' uses multicast VRRP without unicast_peer.",
            })
        for bln, btxt in vbody:
            m = re.match(r"^\s*auth_pass\s+(\S+)", btxt, re.IGNORECASE)
            if m:
                pw = m.group(1).strip('"\'')
                if len(pw) < 8 or pw.lower() in WEAK_PASSWORDS or len(set(pw)) <= 2:
                    findings.append({
                        "rule_id": "KEEPALIVED-AUTH-001",
                        "severity": "HIGH",
                        "line": bln,
                        "message": "Weak/short/default VRRP auth_pass configured.",
                    })

    if vrrp_blocks and not has_vrrp_strict:
        findings.append({
            "rule_id": "KEEPALIVED-STRICT-001",
            "severity": "LOW",
            "line": global_blocks[0][0] if global_blocks else 1,
            "message": "Consider enabling 'vrrp_strict' in global_defs for RFC-compliant VRRP validation.",
        })

    return findings


def main() -> None:
    ap = argparse.ArgumentParser(description="Keepalived keepalived.conf Security Auditor (V2)")
    ap.add_argument("config", type=Path)
    ap.add_argument("--format", choices=["json", "text"], default="json")
    args = ap.parse_args()
    findings = audit_keepalived_conf(args.config.read_text(encoding="utf-8"))
    if args.format == "json":
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] L{f['line']} {f['rule_id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)


if __name__ == "__main__":
    main()
