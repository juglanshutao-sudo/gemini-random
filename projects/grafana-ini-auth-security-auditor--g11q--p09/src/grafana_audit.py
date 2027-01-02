"""Offline Grafana grafana.ini Authentication & Security Auditor CLI (V2)."""
import argparse
import configparser
import json
import sys
from pathlib import Path


def _is_true(val):
    return str(val or "").strip().lower() in ("true", "1", "yes", "on")


def _strip_unquoted_inline_comments(text):
    cleaned = []
    for raw in text.splitlines():
        in_sq = False
        in_dq = False
        out = []
        for idx, ch in enumerate(raw):
            if ch == "'" and not in_dq:
                in_sq = not in_sq
            elif ch == '"' and not in_sq:
                in_dq = not in_dq
            elif ch in (";", "#") and not in_sq and not in_dq:
                if idx == 0 or raw[idx - 1].isspace():
                    break
            out.append(ch)
        cleaned.append("".join(out))
    return "\n".join(cleaned)


def audit_grafana_ini_text(text):
    findings = []
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        cp.read_string(_strip_unquoted_inline_comments(text))
    except configparser.Error as exc:
        return [{"rule": "GRF000", "severity": "HIGH", "message": f"Invalid INI syntax: {exc}"}]

    # Case-insensitive section & key lookup
    cfg = {}
    for sec in cp.sections():
        cfg[sec.strip().lower()] = {k.strip().lower(): v.strip() for k, v in cp.items(sec)}

    def get(sec, key, default=""):
        return cfg.get(sec.lower(), {}).get(key.lower(), default)

    # GRF001: anonymous auth enabled
    if _is_true(get("auth.anonymous", "enabled", "false")):
        role = get("auth.anonymous", "org_role", "Viewer")
        sev = "CRITICAL" if role.lower() in ("admin", "editor") else "MEDIUM"
        findings.append({
            "rule": "GRF001",
            "severity": sev,
            "message": f"[auth.anonymous] is enabled with org_role={role}.",
        })

    # GRF002: cookie_secure not true
    if not _is_true(get("security", "cookie_secure", "false")):
        findings.append({
            "rule": "GRF002",
            "severity": "HIGH",
            "message": "[security] cookie_secure is not true; session cookies can leak over HTTP.",
        })

    # GRF003: disable_sanitize_html = true
    if _is_true(get("panels", "disable_sanitize_html", "false")):
        findings.append({
            "rule": "GRF003",
            "severity": "CRITICAL",
            "message": "[panels] disable_sanitize_html = true enables stored XSS via text panels.",
        })

    # GRF004: allow_embedding = true
    if _is_true(get("security", "allow_embedding", "false")):
        findings.append({
            "rule": "GRF004",
            "severity": "MEDIUM",
            "message": "[security] allow_embedding = true removes X-Frame-Options clickjacking protection.",
        })

    # GRF005: default/weak secret_key
    secret_key = get("security", "secret_key", "")
    if secret_key in ("", "SW2YcwTIb9zpOOhoPsMm"):
        findings.append({
            "rule": "GRF005",
            "severity": "HIGH",
            "message": "[security] secret_key is missing or left at Grafana's well-known default.",
        })

    # GRF006 & GRF011: trivial or plaintext admin_password
    admin_pw = get("security", "admin_password", "")
    if admin_pw.lower() in ("admin", "password", "grafana"):
        findings.append({
            "rule": "GRF006",
            "severity": "CRITICAL",
            "message": "[security] admin_password is set to a trivial default password.",
        })
    elif admin_pw and not admin_pw.startswith(("$__env{", "$__file{", "$__vault{")):
        findings.append({
            "rule": "GRF011",
            "severity": "MEDIUM",
            "message": "[security] admin_password is stored in plaintext; prefer $__env{}, $__file{}, or $__vault{}.",
        })

    # GRF007: allow_sign_up = true
    if _is_true(get("users", "allow_sign_up", "false")):
        findings.append({
            "rule": "GRF007",
            "severity": "MEDIUM",
            "message": "[users] allow_sign_up = true allows open public self-registration.",
        })

    # GRF008: allow_loading_unsigned_plugins (filter empty/whitespace comma tokens)
    unsigned_raw = get("plugins", "allow_loading_unsigned_plugins", "")
    unsigned_list = [p.strip() for p in unsigned_raw.split(",") if p.strip()]
    if unsigned_list:
        findings.append({
            "rule": "GRF008",
            "severity": "HIGH",
            "message": f"[plugins] allow_loading_unsigned_plugins permits unsigned plugin execution: {', '.join(unsigned_list)}.",
        })

    # GRF009: cookie_samesite = disabled / none
    samesite = get("security", "cookie_samesite", "lax").lower()
    if samesite in ("disabled", "none"):
        findings.append({
            "rule": "GRF009",
            "severity": "HIGH",
            "message": f"[security] cookie_samesite = {samesite} weakens CSRF protection; use 'lax' or 'strict'.",
        })

    # GRF010: [server] protocol = http
    proto = get("server", "protocol", "http").lower()
    if proto == "http":
        findings.append({
            "rule": "GRF010",
            "severity": "HIGH",
            "message": "[server] protocol is 'http'; configure 'https' or 'h2' for encrypted transport.",
        })

    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Grafana grafana.ini Security Auditor")
    parser.add_argument("file", help="Path to grafana.ini")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    findings = audit_grafana_ini_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
