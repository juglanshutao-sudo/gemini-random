#!/usr/bin/env python3
"""Lemmy lemmy.hjson / JSON Fediverse Security Auditor (P06)."""
import argparse
import json
import re
from pathlib import Path


def strip_hjson_comments(text: str) -> str:
    # Remove //, #, and /* ... */ comments outside quoted strings
    out = []
    i, n = 0, len(text)
    in_str = None
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == in_str:
                in_str = None
            i += 1
        else:
            if ch in ('"', "'"):
                in_str = ch
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "/":
                while i < n and text[i] != "\n":
                    i += 1
            elif ch == "#":
                while i < n and text[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and text[i + 1] == "*":
                i += 2
                while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                    i += 1
                i += 2
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def parse_lemmy_config(text: str) -> dict:
    clean = strip_hjson_comments(text)
    try:
        data = json.loads(clean)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass
    # Lightweight HJSON key: value fallback for unquoted keys/strings
    flat: dict[str, object] = {}
    section = ""
    for raw in clean.splitlines():
        line = raw.strip().rstrip(",")
        if not line or line in ("{", "}"):
            if line == "}":
                section = ""
            continue
        m_inline = re.match(r'^"?([A-Za-z0-9_]+)"?\s*:\s*\{(.+)\}$', line)
        if m_inline:
            sec_name, body = m_inline.group(1), m_inline.group(2)
            sub: dict[str, object] = {}
            for pair in body.split(","):
                m_p = re.match(r'^\s*"?([A-Za-z0-9_]+)"?\s*:\s*(.+)\s*$', pair)
                if m_p:
                    pk, pv = m_p.group(1), m_p.group(2).strip()
                    if pv.lower() in ("true", "false"):
                        sub[pk] = pv.lower() == "true"
                    elif re.fullmatch(r"-?\d+", pv):
                        sub[pk] = int(pv)
                    elif len(pv) >= 2 and pv[0] == pv[-1] and pv[0] in ('"', "'"):
                        sub[pk] = pv[1:-1]
                    else:
                        sub[pk] = pv
            flat[sec_name] = sub
            continue
        m_sec = re.match(r'^"?([A-Za-z0-9_]+)"?\s*:\s*\{$', line)
        if m_sec:
            section = m_sec.group(1)
            flat.setdefault(section, {})
            continue
        m_kv = re.match(r'^"?([A-Za-z0-9_]+)"?\s*:\s*(.+)$', line)
        if m_kv:
            k, v = m_kv.group(1), m_kv.group(2).strip()
            if v.lower() in ("true", "false"):
                val: object = v.lower() == "true"
            elif re.fullmatch(r"-?\d+", v):
                val = int(v)
            elif len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
                val = v[1:-1]
            else:
                val = v
            if section and isinstance(flat.get(section), dict):
                flat[section][k] = val
            else:
                flat[k] = val
    return flat


def audit_lemmy(text: str) -> dict:
    cfg = parse_lemmy_config(text)
    findings = []

    def add(rid: str, sev: str, msg: str, fix: str):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    # LMY-01: Plaintext TLS disabled
    if cfg.get("tls_enabled") is False:
        add("LMY-01", "HIGH", "tls_enabled is false (federation & cookies over plaintext HTTP).", "Set tls_enabled: true behind HTTPS reverse proxy.")

    # LMY-02: Default or weak jwt_secret / db password
    db = cfg.get("database", {}) if isinstance(cfg.get("database"), dict) else {}
    db_pwd = str(db.get("password", ""))
    if db and (not db_pwd or len(db_pwd) < 14 or db_pwd.lower() in ("password", "lemmy", "changeme", "postgres")):
        add("LMY-02", "CRITICAL", "Weak or default PostgreSQL database.password.", "Generate a >=24-char random password and inject via secret store.")

    # LMY-03: Unauthenticated or weak pictrs api_key
    pictrs = cfg.get("pictrs", {}) if isinstance(cfg.get("pictrs"), dict) else {}
    if pictrs and len(str(pictrs.get("api_key", ""))) < 16:
        add("LMY-03", "HIGH", "pictrs.api_key is missing or shorter than 16 characters.", "Configure a strong >=32-char pictrs.api_key.")

    # LMY-04: SMTP TLS disabled (tls_type: none)
    email = cfg.get("email", {}) if isinstance(cfg.get("email"), dict) else {}
    if str(email.get("tls_type", "")).lower() == "none":
        add("LMY-04", "HIGH", "email.tls_type is set to 'none' (plaintext SMTP credentials).", "Set email.tls_type to 'tls' or 'starttls'.")

    # LMY-05: Federation enabled with wildcard/open debug or localhost hostname
    host = str(cfg.get("hostname", "")).lower()
    if host in ("", "localhost", "127.0.0.1", "lemmy.local"):
        add("LMY-05", "MEDIUM", f"Production hostname is unset or local ({host or 'empty'}).", "Set hostname to your public FQDN.")

    # LMY-06: Setup admin password hardcoded in config
    setup = cfg.get("setup", {}) if isinstance(cfg.get("setup"), dict) else {}
    if setup.get("admin_password"):
        add("LMY-06", "HIGH", "Hardcoded setup.admin_password remains in lemmy.hjson.", "Remove setup block after initial bootstrap.")

    # LMY-07: Rate limits disabled, invalid, or absurdly high
    rl = cfg.get("rate_limit", {}) if isinstance(cfg.get("rate_limit"), dict) else {}
    if "register" in rl and rl["register"] not in (None, ""):
        try:
            reg_val = int(rl["register"])
            if reg_val > 20:
                add("LMY-07", "MEDIUM", f"rate_limit.register={reg_val} is overly permissive.", "Keep rate_limit.register <= 5 per window to mitigate spam floods.")
        except (ValueError, TypeError):
            add("LMY-07", "MEDIUM", f"rate_limit.register={rl['register']!r} is non-integer/invalid.", "Set rate_limit.register to a small integer (<= 5).")

    # LMY-08: Bind address 0.0.0.0 or :: exposed directly
    if str(cfg.get("bind", "")) in ("0.0.0.0", "::"):
        add("LMY-08", "MEDIUM", "Lemmy API binds directly to 0.0.0.0.", "Bind to 127.0.0.1 or internal bridge network behind reverse proxy.")

    # LMY-09: Captcha disabled with open registration
    if cfg.get("captcha_enabled") is False:
        add("LMY-09", "LOW", "captcha_enabled is false.", "Enable captcha or require_application for public instances.")

    weights = {"CRITICAL": 30, "HIGH": 18, "MEDIUM": 8, "LOW": 4}
    score = max(0, 100 - sum(weights[f["severity"]] for f in findings))
    return {"score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    bad = """
    // Insecure Lemmy HJSON
    {
      hostname: "localhost"
      bind: "0.0.0.0"
      tls_enabled: false
      captcha_enabled: false
      database: {
        password: "lemmy"
      }
      pictrs: {
        api_key: "short"
      }
      email: {
        tls_type: "none"
      }
      setup: {
        admin_password: "secret"
      }
      rate_limit: {
        register: 100
      }
    }
    """
    r_bad = audit_lemmy(bad)
    assert r_bad["finding_count"] == 9 and r_bad["score"] == 0, f"Expected 9 findings, got {r_bad}"

    good = json.dumps({
        "hostname": "fediverse.example.org",
        "bind": "127.0.0.1",
        "tls_enabled": True,
        "captcha_enabled": True,
        "database": {"password": "X9!kP2mQ7vL4nR8wZ1tY6bC3"},
        "pictrs": {"api_key": "8f7e6d5c4b3a29181716151413121110"},
        "email": {"tls_type": "tls"},
        "rate_limit": {"register": 3},
    })
    r_ok = audit_lemmy(good)
    assert r_ok["finding_count"] == 0 and r_ok["score"] == 100, f"Expected clean audit, got {r_ok}"
    print(f"LEMMY SELF-TEST PASS: bad_findings={r_bad['finding_count']} (score={r_bad['score']}), ok_findings={r_ok['finding_count']} (score={r_ok['score']})")


def main():
    ap = argparse.ArgumentParser(description="Lemmy lemmy.hjson security auditor")
    ap.add_argument("path", nargs="?", help="Path to lemmy.hjson or JSON file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    txt = Path(args.path).read_text(encoding="utf-8") if args.path else ""
    print(json.dumps(audit_lemmy(txt), indent=2))


if __name__ == "__main__":
    main()
