#!/usr/bin/env python3
"""Zero-dependency static security auditor for Etherpad Lite settings.json (JSONC-aware)."""
from __future__ import annotations
import argparse, json
from dataclasses import dataclass, asdict

@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str

def strip_jsonc(text: str) -> str:
    """Remove // and /* */ comments AND trailing commas outside string literals."""
    out: list[str] = []
    i, n = 0, len(text)
    in_str, esc = False, False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
        else:
            if ch == '"':
                in_str = True; out.append(ch); i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "/":
                i += 2
                while i < n and text[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                i += 2
                while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                    i += 1
                i += 2
            else:
                out.append(ch); i += 1
    # Second pass: strip trailing commas before } or ] strictly outside strings
    s = "".join(out)
    res: list[str] = []
    i, n = 0, len(s)
    in_str, esc = False, False
    while i < n:
        ch = s[i]
        if in_str:
            res.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
        else:
            if ch == '"':
                in_str = True; res.append(ch); i += 1
            elif ch == ",":
                j = i + 1
                while j < n and s[j] in " \t\r\n":
                    j += 1
                if j < n and s[j] in "}]":
                    i += 1  # drop trailing comma
                else:
                    res.append(ch); i += 1
            else:
                res.append(ch); i += 1
    return "".join(res)

def audit_etherpad_settings(text: str) -> dict:
    cfg = json.loads(strip_jsonc(text))
    findings: list[Finding] = []

    if not cfg.get("requireAuthentication", False):
        findings.append(Finding(
            "ETH-001", "HIGH", "Authentication disabled (requireAuthentication=false)",
            "Anonymous users can read and edit pads without login",
            "Set requireAuthentication: true for private/team Etherpad deployments."
        ))

    if cfg.get("requireAuthentication", False) and not cfg.get("requireAuthorization", False):
        findings.append(Finding(
            "ETH-002", "MEDIUM", "Per-pad authorization disabled",
            "requireAuthorization is false; any authenticated user can access all pads",
            "Enable requireAuthorization: true with an authorization plugin."
        ))

    ip = str(cfg.get("ip", "0.0.0.0"))
    ssl = cfg.get("ssl")
    if ip in {"0.0.0.0", "::"} and not (isinstance(ssl, dict) and ssl.get("key") and ssl.get("cert")):
        findings.append(Finding(
            "ETH-003", "HIGH", "Plaintext listener exposed on all interfaces",
            f"ip={ip} with ssl disabled",
            "Bind ip to 127.0.0.1 behind a TLS reverse proxy or configure ssl.key/cert."
        ))

    users = cfg.get("users")
    if isinstance(users, dict):
        weak_pws = {"", "changeme1", "changeme", "admin", "password", "123456", "etherpad"}
        for uname, uobj in users.items():
            if isinstance(uobj, dict) and "password" in uobj:
                pw = str(uobj["password"]).strip()
                sev = "CRITICAL" if (len(pw) < 6 or pw.lower() in weak_pws) else "HIGH"
                findings.append(Finding(
                    "ETH-004", sev, f"Plaintext password for user '{uname}' in settings.json",
                    f"users.{uname}.password stored in plaintext",
                    "Replace plaintext password with bcrypt 'hash' or external OAuth/OIDC auth."
                ))

    if cfg.get("allowUnknownFileEnds", True):
        findings.append(Finding(
            "ETH-005", "MEDIUM", "allowUnknownFileEnds enabled",
            "allowUnknownFileEnds=true relaxes static asset extension filtering",
            "Set allowUnknownFileEnds: false."
        ))

    if cfg.get("exposeVersion", False):
        findings.append(Finding(
            "ETH-006", "LOW", "Server version exposed in HTTP headers",
            "exposeVersion=true leaks exact Etherpad version for CVE fingerprinting",
            "Set exposeVersion: false."
        ))

    if cfg.get("enableAdminUITests", False):
        findings.append(Finding(
            "ETH-007", "HIGH", "Admin UI test endpoints enabled",
            "enableAdminUITests=true exposes test routes in production",
            "Set enableAdminUITests: false."
        ))

    skey = cfg.get("sessionKey")
    if skey is None or not isinstance(skey, str) or len(skey.strip()) < 32 or skey.strip().lower() in {"changeme", "secret", "etherpad"}:
        slen = len(skey.strip()) if isinstance(skey, str) else 0
        findings.append(Finding(
            "ETH-008", "HIGH", "Missing or weak sessionKey configured",
            f"sessionKey missing or length={slen} (<32 chars)",
            "Generate a >=32-byte random sessionKey or explicitly manage SESSIONKEY.txt."
        ))

    weights = {"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}
    score = max(0, 100 - sum(weights[f.severity] for f in findings))
    return {"score": score, "count": len(findings), "findings": [asdict(f) for f in findings]}

INSECURE_JSONC = """
{
  // Etherpad sample insecure settings with comma-brace inside string: ", }"
  "title": "Team Pad, }",
  "ip": "0.0.0.0",
  "port": 9001,
  "requireAuthentication": false,
  "allowUnknownFileEnds": true,
  "exposeVersion": true,
  "enableAdminUITests": true,
  "sessionKey": "changeme",
  "users": {
    "admin": { "password": "Admin", "is_admin": true }
  },
}
"""

HARDENED_JSONC = """
{
  "title": "Hardened Pad, ]",
  "ip": "127.0.0.1",
  "port": 9001,
  "requireAuthentication": true,
  "requireAuthorization": true,
  "allowUnknownFileEnds": false,
  "exposeVersion": false,
  "enableAdminUITests": false,
  "sessionKey": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
  "users": {
    "admin": { "hash": "$2b$12$examplebcrypthashvaluehere00000000000000000000000", "is_admin": true }
  }
}
"""

def self_test() -> None:
    r_bad = audit_etherpad_settings(INSECURE_JSONC)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {"ETH-001", "ETH-003", "ETH-004", "ETH-005", "ETH-006", "ETH-007", "ETH-008"}
    assert ids == expected, f"Expected {expected}, got {ids}"
    pw_f = [f for f in r_bad["findings"] if f["rule_id"] == "ETH-004"][0]
    assert pw_f["severity"] == "CRITICAL", f"Case-insensitive weak pw should be CRITICAL: {pw_f}"
    r_good = audit_etherpad_settings(HARDENED_JSONC)
    assert r_good["count"] == 0 and r_good["score"] == 100, f"Hardened failed: {r_good}"
    print(f"[PASS] P06 Etherpad self-test: insecure={r_bad['count']} findings (score={r_bad['score']}), hardened=0 findings (score=100)")

def main() -> None:
    ap = argparse.ArgumentParser(description="Etherpad settings.json static security auditor")
    ap.add_argument("file", nargs="?", help="Path to settings.json")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test(); return
    if not args.file:
        ap.error("Provide settings.json path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        res = audit_etherpad_settings(f.read())
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"Etherpad Security Score: {res['score']}/100 ({res['count']} findings)")
        for item in res["findings"]:
            print(f"  [{item['severity']}] {item['rule_id']}: {item['title']} — {item['evidence']}")

if __name__ == "__main__":
    main()
