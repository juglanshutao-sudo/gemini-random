#!/usr/bin/env python3
"""Offline OpenSSH sshd_config Security Hardening Auditor CLI (V3)."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

WEAK_CIPHERS = {"3des-cbc", "aes128-cbc", "aes192-cbc", "aes256-cbc", "arcfour", "arcfour128", "arcfour256", "blowfish-cbc", "cast128-cbc", "rijndael-cbc@lysator.liu.se"}
WEAK_MACS = {"hmac-md5", "hmac-md5-96", "hmac-sha1", "hmac-sha1-96", "umac-64@openssh.com", "umac-64-etm@openssh.com", "hmac-md5-etm@openssh.com", "hmac-sha1-etm@openssh.com", "hmac-ripemd160"}
WEAK_KEX = {"diffie-hellman-group1-sha1", "diffie-hellman-group14-sha1", "diffie-hellman-group-exchange-sha1", "gss-gex-sha1-", "gss-group1-sha1-", "gss-group14-sha1-"}


def _strip_inline_comment(line: str) -> str:
    in_q = False
    out = []
    for i, ch in enumerate(line):
        if ch == '"' and (i == 0 or line[i - 1] != '\\'):
            in_q = not in_q
        if ch == '#' and not in_q:
            break
        out.append(ch)
    return "".join(out).strip()


def _unquote(val: str) -> str:
    v = val.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1]
    return v


def parse_sshd_config(text: str) -> Tuple[Dict[str, Tuple[int, str]], List[Tuple[str, int, Dict[str, Tuple[int, str]]]]]:
    """Parse sshd_config respecting OpenSSH first-match-wins semantics, inline comments, quotes, and Match blocks."""
    global_opts: Dict[str, Tuple[int, str]] = {}
    match_blocks: List[Tuple[str, int, Dict[str, Tuple[int, str]]]] = []
    match_index: Dict[str, int] = {}
    cur_match: Dict[str, Tuple[int, str]] | None = None

    for lno, raw in enumerate(text.splitlines(), 1):
        s = _strip_inline_comment(raw)
        if not s:
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)(?:\s*=\s*|\s+)(.+)$", s)
        if not m:
            continue
        key = m.group(1).lower()
        val = _unquote(m.group(2))
        if key == "match":
            norm_crit = " ".join(val.split())
            if norm_crit in match_index:
                cur_match = match_blocks[match_index[norm_crit]][2]
            else:
                cur_match = {}
                match_index[norm_crit] = len(match_blocks)
                match_blocks.append((norm_crit, lno, cur_match))
            continue
        target = cur_match if cur_match is not None else global_opts
        if key not in target:
            target[key] = (lno, val)
    return global_opts, match_blocks


def _check_algo_list(rule_id: str, label: str, lno: int, val: str, weak_set: set, ctx: str = "") -> List[Dict]:
    findings = []
    # OpenSSH: leading '-' removes algorithms rather than enabling them
    if val.strip().startswith("-"):
        return findings
    bad = []
    for tok in val.split(","):
        raw_tok = tok.strip()
        if not raw_tok or raw_tok.startswith("-"):
            continue
        t = raw_tok.lstrip("+^").lower()
        if t in weak_set or any(w.endswith("-") and t.startswith(w) for w in weak_set):
            bad.append(t)
    if bad:
        prefix = f"[{ctx}] " if ctx else ""
        findings.append({
            "rule": rule_id, "severity": "HIGH", "line": lno,
            "message": f"{prefix}Weak {label} enabled: {', '.join(bad)}."
        })
    return findings


def _audit_scope(opts: Dict[str, Tuple[int, str]], ctx: str = "") -> List[Dict]:
    findings: List[Dict] = []
    prefix = f"[{ctx}] " if ctx else ""
    if "permitrootlogin" in opts:
        lno, v = opts["permitrootlogin"]
        if v.lower() in ("yes", "without-password", "prohibit-password"):
            sev = "CRITICAL" if v.lower() == "yes" else "MEDIUM"
            findings.append({"rule": "SSH001", "severity": sev, "line": lno, "message": f"{prefix}PermitRootLogin is '{v}' (recommended: 'no')."})
    if "permitemptypasswords" in opts:
        lno, v = opts["permitemptypasswords"]
        if v.lower() == "yes":
            findings.append({"rule": "SSH002", "severity": "CRITICAL", "line": lno, "message": f"{prefix}PermitEmptyPasswords is enabled ('yes')."})
    if "passwordauthentication" in opts:
        lno, v = opts["passwordauthentication"]
        if v.lower() == "yes":
            findings.append({"rule": "SSH003", "severity": "HIGH", "line": lno, "message": f"{prefix}PasswordAuthentication is 'yes' (prefer key-based auth only)."})
    if "x11forwarding" in opts:
        lno, v = opts["x11forwarding"]
        if v.lower() == "yes":
            findings.append({"rule": "SSH004", "severity": "MEDIUM", "line": lno, "message": f"{prefix}X11Forwarding is 'yes' (disable unless strictly required)."})
    if "maxauthtries" in opts:
        lno, v = opts["maxauthtries"]
        try:
            if int(v) > 4:
                findings.append({"rule": "SSH005", "severity": "MEDIUM", "line": lno, "message": f"{prefix}MaxAuthTries is {v} (recommended <= 4)."})
        except ValueError:
            findings.append({"rule": "SSH005", "severity": "MEDIUM", "line": lno, "message": f"{prefix}Invalid MaxAuthTries value: '{v}'."})
    if "ciphers" in opts:
        findings.extend(_check_algo_list("SSH006", "Ciphers", opts["ciphers"][0], opts["ciphers"][1], WEAK_CIPHERS, ctx))
    if "macs" in opts:
        findings.extend(_check_algo_list("SSH007", "MACs", opts["macs"][0], opts["macs"][1], WEAK_MACS, ctx))
    if "kexalgorithms" in opts:
        findings.extend(_check_algo_list("SSH008", "KexAlgorithms", opts["kexalgorithms"][0], opts["kexalgorithms"][1], WEAK_KEX, ctx))
    return findings


def audit_sshd_config(text: str) -> List[Dict]:
    g, matches = parse_sshd_config(text)
    findings = _audit_scope(g)
    for crit, _, mopts in matches:
        findings.extend(_audit_scope(mopts, ctx=f"Match {crit}"))
    return findings


def run_self_tests() -> int:
    # 1. First-match-wins test + inline comments + quotes
    cfg1 = 'PermitRootLogin "no" # hardened\nPermitRootLogin yes\nPasswordAuthentication no\nMaxAuthTries 3 # ok\n'
    assert audit_sshd_config(cfg1) == [], f"Unexpected findings: {audit_sshd_config(cfg1)}"

    # 2. Weak crypto & bad global settings with inline comments
    cfg2 = (
        "PermitRootLogin yes # temp\n"
        "PermitEmptyPasswords yes\n"
        "PasswordAuthentication yes # legacy\n"
        "X11Forwarding yes\n"
        "MaxAuthTries 8 # too high\n"
        "Ciphers aes128-cbc,chacha20-poly1305@openssh.com # old\n"
        "MACs hmac-sha1,hmac-sha2-256-etm@openssh.com\n"
        "KexAlgorithms diffie-hellman-group1-sha1,curve25519-sha256\n"
    )
    r2 = {f["rule"] for f in audit_sshd_config(cfg2)}
    assert r2 == {"SSH001", "SSH002", "SSH003", "SSH004", "SSH005", "SSH006", "SSH007", "SSH008"}, f"Missing rules: {r2}"

    # 3. OpenSSH '-' removal operator must NOT false-positive
    cfg3 = "Ciphers -aes128-cbc,-3des-cbc\nMACs -hmac-sha1\nKexAlgorithms -diffie-hellman-group1-sha1\n"
    assert audit_sshd_config(cfg3) == [], f"False positive on '-' removal: {audit_sshd_config(cfg3)}"

    # 4. Match block full audit (including PasswordAuthentication & MaxAuthTries) + duplicate Match merge
    cfg4 = (
        "PermitRootLogin no\n"
        "Match User admin\n"
        "  PermitRootLogin yes\n"
        "  PasswordAuthentication yes\n"
        "  MaxAuthTries 6\n"
        "Match User admin\n"
        "  PermitRootLogin no\n"
    )
    r4 = {f["rule"] for f in audit_sshd_config(cfg4)}
    assert r4 == {"SSH001", "SSH003", "SSH005"}, f"Match audit failed: {r4}"

    print("ssh_audit self-test: 4/4 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline OpenSSH sshd_config security auditor.")
    ap.add_argument("file", nargs="?", help="Path to sshd_config")
    ap.add_argument("--json", action="store_true", help="Output JSON findings")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.file:
        ap.error("Provide a sshd_config path or --self-test")
    try:
        txt = Path(args.file).read_text(encoding="utf-8")
    except OSError as e:
        print(f"Error reading {args.file}: {e}", file=sys.stderr)
        return 2
    findings = audit_sshd_config(txt)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} L{f['line']}: {f['message']}")
        if not findings:
            print("OK: No sshd_config security findings.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
