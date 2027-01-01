#!/usr/bin/env python3
"""copyparty file server copyparty.conf security auditor."""
import argparse
import json
import re


def strip_conf_comment(raw: str) -> str:
    s = raw.strip()
    if not s or s.startswith("#"):
        return ""
    for i, ch in enumerate(s):
        if ch == "#" and i > 0 and s[i - 1].isspace():
            return s[:i].strip()
    return s


def parse_copyparty_conf(text: str) -> dict:
    section = None
    globals_cfg = []
    accounts = {}
    volumes = {}
    for raw in text.splitlines():
        line = strip_conf_comment(raw)
        if not line:
            continue
        m = re.match(r"^\[(.+)\]$", line)
        if m:
            section = m.group(1).strip()
            if section not in ("global", "accounts", "groups"):
                volumes.setdefault(section, {"path": None, "accs": [], "flags": []})
            continue
        if section == "global":
            globals_cfg.append(line)
        elif section == "accounts":
            if ":" in line:
                u, p = line.split(":", 1)
                accounts[u.strip()] = p.strip()
        elif section and section in volumes:
            if line.startswith("accs:"):
                continue
            if re.match(r"^[rwmdgAaG.]+:\s*", line):
                volumes[section]["accs"].append(line)
            elif line.startswith("flags:"):
                continue
            elif volumes[section]["path"] is None and (line.startswith("/") or line.startswith("./")):
                volumes[section]["path"] = line
            else:
                volumes[section]["flags"].append(line)
    return {"global": globals_cfg, "accounts": accounts, "volumes": volumes}


def audit_conf(text: str) -> dict:
    cfg = parse_copyparty_conf(text)
    findings = []

    def add(rule_id: str, severity: str, target: str, message: str, remediation: str):
        findings.append({"rule_id": rule_id, "severity": severity, "target": target, "message": message, "remediation": remediation})

    g_tokens = {line.split(":", 1)[0].strip(): (line.split(":", 1)[1].strip() if ":" in line else True) for line in cfg["global"]}

    # CP001: Anonymous write/admin permissions (* in accs)
    for vol, vdata in cfg["volumes"].items():
        for acc in vdata["accs"]:
            perms, users = acc.split(":", 1)
            user_list = [u.strip() for u in re.split(r"[\s,]+", users) if u.strip()]
            if "*" in user_list and any(ch in perms for ch in ("w", "d", "m", "A")):
                add("CP001", "CRITICAL", f"[{vol}]",
                    f"Anonymous wildcard '*' granted write/delete/admin permissions ({perms}).",
                    "Restrict '*' to read-only ('r') or require authenticated accounts for writes.")

    # CP002: Plaintext weak passwords or malformed short '+' hashes in [accounts]
    for user, pw in cfg["accounts"].items():
        if pw.startswith("+"):
            if len(pw) < 20:
                add("CP002", "CRITICAL", f"[accounts]/{user}",
                    f"Account '{user}' has a malformed or abnormally short hashed password ('+...').",
                    "Generate a full argon2/scrypt hash via `copyparty --ah-alg argon2`.")
        elif len(pw) < 12 or pw.lower() in ("password", "admin", "123456", "changeme", "copyparty"):
            add("CP002", "CRITICAL", f"[accounts]/{user}",
                f"Account '{user}' uses a short or weak plaintext password.",
                "Enable ah-alg (argon2) hashed passwords or use >=16-char random secrets.")

    # CP003: Plaintext password storage (ah-alg not configured)
    if cfg["accounts"] and "ah-alg" not in g_tokens:
        add("CP003", "MEDIUM", "[global]",
            "Account passwords are stored in plaintext (ah-alg not enabled).",
            "Configure `ah-alg: argon2` and store hashed passwords in [accounts].")

    # CP004: Bound to 0.0.0.0 / :: without TLS (rproxy only counts if integer >= 1)
    bind = str(g_tokens.get("i", "0.0.0.0"))
    rproxy_valid = False
    if "rproxy" in g_tokens and g_tokens["rproxy"] is not True:
        try:
            rproxy_valid = int(str(g_tokens["rproxy"]).strip()) >= 1
        except ValueError:
            rproxy_valid = False
    has_tls = ("cert" in g_tokens) or ("https-only" in g_tokens) or rproxy_valid
    if any(b in bind for b in ("0.0.0.0", "::")) and not has_tls:
        add("CP004", "HIGH", "[global]/i",
            f"Server binds to '{bind}' without TLS (`cert`/`https-only`) or valid reverse-proxy (`rproxy >= 1`) configuration.",
            "Bind to 127.0.0.1 behind a TLS reverse proxy with `rproxy: 1`, or configure `https-only` + `cert`.")

    # CP005: Unbounded X-Forwarded-For trust (rproxy: -1)
    if str(g_tokens.get("rproxy", "")).strip() == "-1":
        add("CP005", "HIGH", "[global]/rproxy",
            "rproxy: -1 trusts the leftmost X-Forwarded-For IP, allowing client IP spoofing and rate-limit bypass.",
            "Set `rproxy: 1` (exact number of trusted reverse proxies).")

    # CP006: Unrestricted dotfile exposure (global or per-volume flags)
    if "dotfiles" in g_tokens:
        add("CP006", "HIGH", "[global]/dotfiles",
            "Global `dotfiles` option exposes hidden files (.env, .git, .ssh) in served directories.",
            "Remove `dotfiles` unless explicitly required on an isolated non-sensitive volume.")
    for vol, vdata in cfg["volumes"].items():
        if any(re.match(r"^dotfiles\b", fl.strip()) for fl in vdata["flags"]):
            add("CP006", "HIGH", f"[{vol}]/dotfiles",
                f"Volume [{vol}] enables `dotfiles`, exposing hidden files (.env, .git, .ssh).",
                "Remove `dotfiles` from volume flags unless explicitly required.")

    # CP007: Dangerous HTML/JS inline rendering
    for vol, vdata in cfg["volumes"].items():
        if any("html_head" in fl or "unsafe" in fl for fl in vdata["flags"]):
            add("CP007", "HIGH", f"[{vol}]",
                "Volume enables unsafe HTML injection or unescaped rendering flags.",
                "Remove unsafe HTML flags to prevent stored XSS on uploaded files.")

    # CP008: Missing upload rate/size limits on writable volumes
    has_writable = any(any(ch in a.split(":", 1)[0] for ch in ("w", "A")) for v in cfg["volumes"].values() for a in v["accs"])
    if has_writable and "max-vol" not in g_tokens and not any("vmaxb" in fl or "maxb" in fl for v in cfg["volumes"].values() for fl in v["flags"]):
        add("CP008", "MEDIUM", "[global]",
            "Writable volumes have no quota (`vmaxb`/`maxb`), risking disk exhaustion DoS.",
            "Add `vmaxb` or `maxb` quota flags to writable volumes.")

    weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
    score = max(0, 100 - sum(weights.get(f["severity"], 5) for f in findings))
    return {"tool": "copyparty-conf-auditor", "score": score, "finding_count": len(findings), "findings": findings}


def self_test():
    vuln = """
[global]
  i: 0.0.0.0
  rproxy: -1
  dotfiles

[accounts]
  admin: admin
  badhash: +123

[/public]
  /srv/public
  accs:
    rwda: *
  flags:
    unsafe_html
"""
    rv = audit_conf(vuln)
    ids = {f["rule_id"] for f in rv["findings"]}
    assert {"CP001", "CP002", "CP003", "CP004", "CP005", "CP006", "CP007", "CP008"}.issubset(ids), f"Missing: {ids}"

    hard = """
[global]
  i: 127.0.0.1
  rproxy: 1
  ah-alg: argon2

[accounts]
  admin: +argon2id$v=19$m=65536,t=3,p=4$c2FsdHNhbHQ#aGFzaGhhc2g

[/files]
  /srv/files
  accs:
    r: *
    rwmd: admin
  flags:
    vmaxb: 10g
"""
    rh = audit_conf(hard)
    assert rh["finding_count"] == 0 and rh["score"] == 100, f"Hardened unexpected: {rh}"
    print(f"COPYPARTY AUDITOR SELF-TEST PASS: vuln_findings={rv['finding_count']}, hardened_score={rh['score']}")


def main():
    ap = argparse.ArgumentParser(description="Audit copyparty.conf security configuration")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide a copyparty.conf path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_conf(fh.read())
    print(json.dumps(res, indent=2) if args.json else f"Score: {res['score']}/100 ({res['finding_count']} findings)")


if __name__ == "__main__":
    main()
