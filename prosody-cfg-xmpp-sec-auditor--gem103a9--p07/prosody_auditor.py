#!/usr/bin/env python3
"""Prosody XMPP prosody.cfg.lua Security & Hardening Auditor."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import List, Dict

@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str

def _strip_lua_comments(text: str) -> List[tuple]:
    out = []
    cur = []
    lineno = 1
    in_sq = False
    in_dq = False
    long_eq = None  # int count of '=' when inside --[=[ ... ]=]
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if long_eq is not None:
            closer = "]" + ("=" * long_eq) + "]"
            if text.startswith(closer, i):
                long_eq = None
                i += len(closer)
                continue
            if ch == "\n":
                out.append((lineno, "".join(cur).strip()))
                cur = []
                lineno += 1
            i += 1
            continue
        if in_sq:
            cur.append(ch)
            if ch == "\\" and i + 1 < n:
                cur.append(nxt)
                i += 2
                continue
            if ch == "'":
                in_sq = False
            elif ch == "\n":
                out.append((lineno, "".join(cur[:-1]).strip()))
                cur = []
                lineno += 1
            i += 1
            continue
        if in_dq:
            cur.append(ch)
            if ch == "\\" and i + 1 < n:
                cur.append(nxt)
                i += 2
                continue
            if ch == '"':
                in_dq = False
            elif ch == "\n":
                out.append((lineno, "".join(cur[:-1]).strip()))
                cur = []
                lineno += 1
            i += 1
            continue
        # Normal Lua code state
        if ch == "\n":
            out.append((lineno, "".join(cur).strip()))
            cur = []
            lineno += 1
            i += 1
        elif ch == "-" and nxt == "-":
            m_long = re.match(r"--\[(=*)\[", text[i:])
            if m_long:
                long_eq = len(m_long.group(1))
                i += len(m_long.group(0))
            else:
                while i < n and text[i] != "\n":
                    i += 1
        elif ch == "'":
            in_sq = True
            cur.append(ch)
            i += 1
        elif ch == '"':
            in_dq = True
            cur.append(ch)
            i += 1
        else:
            cur.append(ch)
            i += 1
    if cur or text.endswith("\n"):
        out.append((lineno, "".join(cur).strip()))
    return out

def audit_prosody_cfg(content: str) -> Dict:
    findings: List[Finding] = []
    lines = _strip_lua_comments(content)
    joined = "\n".join(l for _, l in lines)
    seen = set()

    for lineno, line in lines:
        if not line:
            continue
        m = re.search(r"\bc2s_require_encryption\s*=\s*(true|false)", line)
        if m:
            seen.add("c2s_require_encryption")
            if m.group(1) == "false":
                findings.append(Finding(
                    "PROSODY-001", "CRITICAL", lineno,
                    "Client-to-server TLS encryption is disabled (c2s_require_encryption = false).",
                    "Set c2s_require_encryption = true."
                ))

        m = re.search(r"\bs2s_require_encryption\s*=\s*(true|false)", line)
        if m:
            seen.add("s2s_require_encryption")
            if m.group(1) == "false":
                findings.append(Finding(
                    "PROSODY-002", "HIGH", lineno,
                    "Server-to-server TLS encryption is disabled (s2s_require_encryption = false).",
                    "Set s2s_require_encryption = true."
                ))

        m = re.search(r"\bs2s_secure_auth\s*=\s*(true|false)", line)
        if m:
            seen.add("s2s_secure_auth")
            if m.group(1) == "false":
                findings.append(Finding(
                    "PROSODY-003", "HIGH", lineno,
                    "Server-to-server certificate authentication is disabled (s2s_secure_auth = false).",
                    "Set s2s_secure_auth = true to enforce valid X.509 certificates for federated servers."
                ))

        m = re.search(r"\ballow_registration\s*=\s*(true|false)", line)
        if m and m.group(1) == "true":
            findings.append(Finding(
                "PROSODY-004", "HIGH", lineno,
                "Open in-band account registration is enabled (allow_registration = true).",
                "Set allow_registration = false or gate registration behind mod_invites."
            ))

        m = re.search(r"""\bauthentication\s*=\s*["\x27]([^"\x27]+)["\x27]""", line)
        if m:
            seen.add("authentication")
            if m.group(1) == "internal_plain":
                findings.append(Finding(
                    "PROSODY-005", "CRITICAL", lineno,
                    "Plaintext password storage configured (authentication = 'internal_plain').",
                    "Use authentication = 'internal_hashed' (SCRAM-SHA-256 salted hashes)."
                ))

        m = re.search(r"""\bprotocol\s*=\s*["\x27]([^"\x27]+)["\x27]""", line)
        if m and re.search(r"sslv[23]|tlsv1(_1)?\b", m.group(1), re.I):
            findings.append(Finding(
                "PROSODY-006", "HIGH", lineno,
                f"Deprecated SSL/TLS protocol specified: '{m.group(1)}'.",
                "Use protocol = 'tlsv1_2+' (or Prosody defaults enforcing TLS 1.2+)."
            ))

        # Multiline interface & modules_disabled checks handled below on joined text

        if re.search(r'\bconsider_bosh_secure\s*=\s*true', line):
            findings.append(Finding(
                "PROSODY-009", "MEDIUM", lineno,
                "consider_bosh_secure = true trusts unverified BOSH connections as encrypted.",
                "Only enable if BOSH is strictly isolated to localhost behind an HTTPS reverse proxy."
            ))

    # PROSODY-007: Multiline-safe wildcard interface binding check
    for m_if in re.finditer(r"""\b(admin_interfaces|http_interfaces)\s*=\s*\{[^}]*["\x27](\*|0\.0\.0\.0|::)["\x27]""", joined, re.DOTALL):
        ln = joined[:m_if.start()].count("\n") + 1
        findings.append(Finding(
            "PROSODY-007", "HIGH", ln,
            f"Sensitive interface ({m_if.group(1)}) bound to wildcard address '{m_if.group(2)}'.",
            "Bind admin_interfaces/http_interfaces to 127.0.0.1 / ::1 behind a TLS reverse proxy."
        ))

    # PROSODY-008: admin_telnet check excluding modules_disabled blocks
    without_disabled = re.sub(r"\bmodules_disabled\s*=\s*\{[^}]*\}", "", joined, flags=re.DOTALL)
    m_tel = re.search(r"""["\x27]admin_telnet["\x27]""", without_disabled)
    if m_tel:
        ln = without_disabled[:m_tel.start()].count("\n") + 1
        findings.append(Finding(
            "PROSODY-008", "MEDIUM", ln,
            "Unencrypted admin_telnet module enabled; prefer admin_shell over Unix domain socket.",
            "Replace 'admin_telnet' with 'admin_shell' (Prosody 0.12+)."
        ))

    for req_key, rid, msg in (
        ("c2s_require_encryption", "PROSODY-010", "c2s_require_encryption is not explicitly configured."),
        ("s2s_secure_auth", "PROSODY-011", "s2s_secure_auth is not explicitly configured."),
    ):
        if req_key not in seen:
            findings.append(Finding(rid, "MEDIUM", 0, msg, f"Explicitly set {req_key} = true."))

    weights = {"CRITICAL": 30, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    risk = min(100, sum(weights[f.severity] for f in findings))
    return {
        "score": max(0, 100 - risk),
        "risk_score": risk,
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }

def main():
    ap = argparse.ArgumentParser(description="Audit Prosody XMPP prosody.cfg.lua.")
    ap.add_argument("file", help="Path to prosody.cfg.lua")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    res = audit_prosody_cfg(open(args.file, encoding="utf-8").read())
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Prosody Security Score: {res['score']}/100 ({res['finding_count']} findings)")
        for f in res["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} (L{f['line']}): {f['message']}")
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)

if __name__ == "__main__":
    main()
