#!/usr/bin/env python3
"""OpenSSH sshd_config Hardening Auditor (first-match-wins + Match block aware).
Rules:
  SSH-001: PermitRootLogin yes / without-password
  SSH-002: PasswordAuthentication yes or PermitEmptyPasswords yes
  SSH-003: X11Forwarding yes or AllowAgentForwarding yes
  SSH-004: MaxAuthTries > 4
  SSH-005: Weak Ciphers / MACs / KexAlgorithms (token-level, ignores '-algo' removals)
  SSH-006: PubkeyAuthentication no or UsePAM no
"""
import argparse, json, re, sys
from pathlib import Path

WEAK_TOKENS = {
    "arcfour", "arcfour128", "arcfour256", "3des-cbc", "aes128-cbc", "aes192-cbc", "aes256-cbc",
    "hmac-md5", "hmac-md5-96", "hmac-sha1", "hmac-sha1-96",
    "diffie-hellman-group1-sha1", "diffie-hellman-group14-sha1", "diffie-hellman-group-exchange-sha1",
}

def strip_comment(line: str) -> str:
    in_sq = in_dq = False
    out = []
    for ch in line:
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "#" and not in_sq and not in_dq:
            break
        out.append(ch)
    return "".join(out).strip()

def _weak_crypto_hits(val: str) -> list[str]:
    hits = []
    for raw_tok in val.split(","):
        tok = raw_tok.strip().lower()
        if not tok or tok.startswith("-"):
            continue
        tok = tok.lstrip("+^")
        if tok in WEAK_TOKENS:
            hits.append(tok)
    return hits

def _eval_directive(key: str, val: str, lineno: int, scope: str, findings: list[dict]):
    vl = val.lower()
    prefix = f"[{scope}] " if scope != "global" else ""
    if key == "permitrootlogin" and vl != "no":
        sev = "CRITICAL" if vl == "yes" else "MEDIUM"
        findings.append({"rule": "SSH-001", "severity": sev, "line": lineno, "scope": scope, "message": f"{prefix}PermitRootLogin is '{val}'; set to 'no'."})
    elif key == "passwordauthentication" and vl == "yes":
        sev = "HIGH" if scope == "global" else "MEDIUM"
        findings.append({"rule": "SSH-002", "severity": sev, "line": lineno, "scope": scope, "message": f"{prefix}PasswordAuthentication is enabled."})
    elif key == "permitemptypasswords" and vl == "yes":
        findings.append({"rule": "SSH-002", "severity": "CRITICAL", "line": lineno, "scope": scope, "message": f"{prefix}PermitEmptyPasswords is enabled."})
    elif key in ("x11forwarding", "allowagentforwarding") and vl == "yes":
        findings.append({"rule": "SSH-003", "severity": "MEDIUM", "line": lineno, "scope": scope, "message": f"{prefix}{key} is enabled."})
    elif key == "maxauthtries":
        try:
            if int(vl) > 4:
                findings.append({"rule": "SSH-004", "severity": "MEDIUM", "line": lineno, "scope": scope, "message": f"{prefix}MaxAuthTries={vl} exceeds recommended maximum 4."})
        except ValueError:
            pass
    elif key in ("ciphers", "macs", "kexalgorithms"):
        weak = _weak_crypto_hits(val)
        if weak:
            findings.append({"rule": "SSH-005", "severity": "HIGH", "line": lineno, "scope": scope, "message": f"{prefix}Weak {key} enabled: {', '.join(weak)}."})
    elif key == "pubkeyauthentication" and vl == "no":
        findings.append({"rule": "SSH-006", "severity": "HIGH", "line": lineno, "scope": scope, "message": f"{prefix}PubkeyAuthentication is disabled."})
    elif key == "usepam" and vl == "no":
        findings.append({"rule": "SSH-006", "severity": "MEDIUM", "line": lineno, "scope": scope, "message": f"{prefix}UsePAM is disabled."})

def audit_sshd(text: str) -> list[dict]:
    findings = []
    seen_global = {}
    current_scope = "global"
    seen_in_match = set()

    for lineno, raw in enumerate(text.splitlines(), 1):
        clean = strip_comment(raw)
        if not clean:
            continue
        parts = re.split(r"[\s=]+", clean, maxsplit=1)
        if len(parts) < 2:
            continue
        key, val = parts[0].lower(), parts[1].strip()
        if key == "match":
            current_scope = f"Match {val}"
            seen_in_match = set()
            continue
        if current_scope == "global":
            if key in seen_global:
                continue  # OpenSSH first-match-wins
            seen_global[key] = (lineno, val)
        else:
            if key in seen_in_match:
                continue
            seen_in_match.add(key)
        _eval_directive(key, val, lineno, current_scope, findings)
    return findings

def self_test():
    bad = """
PermitRootLogin yes
PasswordAuthentication yes
PermitEmptyPasswords yes
X11Forwarding yes
MaxAuthTries 8
Ciphers aes128-cbc,chacha20-poly1305@openssh.com
UsePAM no
"""
    f_bad = audit_sshd(bad)
    rules = {f["rule"] for f in f_bad}
    assert rules == {"SSH-001", "SSH-002", "SSH-003", "SSH-004", "SSH-005", "SSH-006"}, f"Missing rules: {rules}"

    # Verify first-match-wins, '-' crypto removal, and Match block scoping
    good_fmw = """
PermitRootLogin no
PermitRootLogin yes
PasswordAuthentication no
PermitEmptyPasswords no
X11Forwarding no
MaxAuthTries 3
Ciphers -aes128-cbc,chacha20-poly1305@openssh.com,aes256-gcm@openssh.com
PubkeyAuthentication yes
UsePAM yes
"""
    f_good = audit_sshd(good_fmw)
    assert f_good == [], f"Expected 0 findings on first-match-wins & removal config, got {f_good}"

    match_cfg = """
PasswordAuthentication no
Match Address 10.0.0.0/8
  PasswordAuthentication yes
"""
    f_match = audit_sshd(match_cfg)
    assert len(f_match) == 1 and f_match[0]["scope"].startswith("Match "), f"Expected scoped Match finding, got {f_match}"
    print(json.dumps({"status": "PASS", "bad_findings": len(f_bad), "good_findings": 0, "match_scoped": True}, indent=2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.config:
        ap.error("Provide an sshd_config path or --self-test")
    findings = audit_sshd(Path(args.config).read_text())
    print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0)

if __name__ == "__main__":
    main()
