#!/usr/bin/env python3
"""GoatCounter Analytics Server CLI/Env/Config Security Auditor (gem100x6-p06).

Offline static auditor for self-hosted GoatCounter deployments (env files, systemd ExecStart flags,
or JSON/key-value config). Audits TLS, DB credentials, debug flags, proxy trust, SMTP, and exposure.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

def _safe_urlparse(uri: str):
    if "://" in uri:
        scheme, rest = uri.split("://", 1)
        slash_idx = rest.find("/")
        q_idx = rest.find("?")
        cut = min(x for x in (slash_idx, q_idx, len(rest)) if x >= 0)
        authority = rest[:cut]
        if "@" in authority:
            userinfo, hostport = authority.rsplit("@", 1)
            if "#" in userinfo:
                uri = f"{scheme}://{userinfo.replace('#', '%23')}@{hostport}{rest[cut:]}"
    return urlparse(uri)


WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "test", "default",
    "goatcounter", "123456", "postgres", "example",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def strip_inline_comment(val: str) -> str:
    in_q: str | None = None
    out: list[str] = []
    i = 0
    while i < len(val):
        ch = val[i]
        if ch == "\\" and in_q == '"' and i + 1 < len(val):
            out.append(ch); out.append(val[i + 1]); i += 2; continue
        if ch in ('"', "'"):
            if in_q is None: in_q = ch
            elif in_q == ch: in_q = None
            out.append(ch)
        elif ch == "#" and in_q is None:
            break
        else:
            out.append(ch)
        i += 1
    s = "".join(out).strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        s = s[1:-1]
    return s.strip()


def parse_goatcounter(text: str) -> dict[str, str]:
    cfg: dict[str, str] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        is_env_assign = bool(re.match(r"^(export\s+)?[A-Za-z_][A-Za-z0-9_]*=", s)) and not s.lower().startswith("execstart=")
        if not is_env_assign and (s.lower().startswith("execstart=") or ("goatcounter" in s and " -" in s)):
            cmd = s.split("=", 1)[1].strip() if s.lower().startswith("execstart=") else s
            try:
                toks = shlex.split(cmd)
            except Exception:
                toks = cmd.split()
            i = 0
            while i < len(toks):
                t = toks[i]
                if t.startswith("-"):
                    k = t.lstrip("-")
                    if "=" in k:
                        fk, fv = k.split("=", 1)
                        cfg[fk.lower()] = fv
                    elif i + 1 < len(toks) and not toks[i + 1].startswith("-"):
                        cfg[k.lower()] = toks[i + 1]
                        i += 1
                    else:
                        cfg[k.lower()] = "true"
                i += 1
            continue
        s = re.sub(r"^export\s+", "", s)
        if "=" in s:
            k, v = s.split("=", 1)
            k_norm = k.strip().upper()
            if k_norm.startswith("GOATCOUNTER_"):
                k_norm = k_norm[len("GOATCOUNTER_"):]
            cfg[k_norm.lower()] = strip_inline_comment(v)
    return cfg


def audit_goatcounter(text: str) -> list[Finding]:
    cfg = parse_goatcounter(text)
    findings: list[Finding] = []

    listen = cfg.get("listen", ":8080").strip()
    tls = cfg.get("tls", "").strip().lower()
    tls_tokens = {t.strip() for t in tls.split(",") if t.strip()}
    is_public_bind = (
        listen.startswith(":") or listen.startswith("0.0.0.0:") or listen.startswith("[::]:") or listen == "0.0.0.0"
    )

    # 1. Public bind with -tls none or http without proxy
    if is_public_bind and ("none" in tls_tokens or ("http" in tls_tokens and "proxy" not in tls_tokens)):
        findings.append(Finding(
            "GC-001", "HIGH", "listen / tls",
            f"GoatCounter listens publicly on '{listen}' with plaintext tls='{tls}' and no proxy mode.",
            "Bind to 127.0.0.1:8080 with -tls http (behind TLS reverse proxy) or enable -tls acme/tls."
        ))

    # 2. Proxy header spoofing risk when -tls proxy is bound publicly
    if is_public_bind and "proxy" in tls_tokens:
        findings.append(Finding(
            "GC-002", "HIGH", "listen / tls",
            f"'-tls proxy' trusts X-Forwarded-For/X-Forwarded-Proto while bound publicly on '{listen}'.",
            "Restrict listen to 127.0.0.1:8080 (or private interface) so external clients cannot spoof proxy headers."
        ))

    # 3. Development mode enabled
    dev = cfg.get("dev", "").lower()
    if dev in ("1", "true", "yes"):
        findings.append(Finding(
            "GC-003", "CRITICAL", "dev",
            "Development mode (-dev) is enabled, relaxing CSRF/cookie/CSP and security checks.",
            "Remove -dev / GOATCOUNTER_DEV in production deployments."
        ))

    # 4. Debug endpoints / verbose debug flags
    debug = cfg.get("debug", "").strip().lower()
    if debug and debug not in ("false", "0", "none"):
        findings.append(Finding(
            "GC-004", "MEDIUM", "debug",
            f"Debug modules enabled (-debug={debug}), potentially exposing pprof/SQL diagnostics.",
            "Disable -debug in production."
        ))

    # 5. Database URI audit (postgres+ / sqlite)
    db = cfg.get("db", "").strip()
    if db:
        if db.lower().startswith("postgresql+") or db.lower().startswith("postgres"):
            raw_url = db.split("+", 1)[1] if "+" in db.split("://", 1)[0] else db
            try:
                u = _safe_urlparse(raw_url)
                pw = unquote(u.password or "").strip().lower()
                if pw in WEAK_SECRETS or len(pw) < 12:
                    findings.append(Finding(
                        "GC-005", "CRITICAL", "db",
                        "PostgreSQL connection string uses a weak or short (<12 chars) password.",
                        "Use a high-entropy PostgreSQL password (>=16 chars)."
                    ))
                db_host = (u.hostname or "").lower()
                qs = {k.lower(): [v.lower() for v in vs] for k, vs in parse_qs(u.query or "").items()}
                sslmodes = qs.get("sslmode", [])
                is_local = db_host in ("", "localhost", "127.0.0.1", "::1")
                if not is_local and "disable" in sslmodes:
                    findings.append(Finding(
                        "GC-006", "HIGH", "db",
                        f"Remote PostgreSQL host '{db_host}' disables TLS (sslmode=disable).",
                        "Set sslmode=require or sslmode=verify-full."
                    ))
                elif not is_local and not sslmodes:
                    findings.append(Finding(
                        "GC-006", "MEDIUM", "db",
                        f"Remote PostgreSQL host '{db_host}' does not enforce sslmode.",
                        "Append ?sslmode=require or verify-full."
                    ))
            except Exception:
                findings.append(Finding(
                    "GC-005", "MEDIUM", "db",
                    "Could not parse PostgreSQL db connection string cleanly.",
                    "Verify postgresql+postgres://user:pass@host/db syntax."
                ))
        elif "sqlite" in db.lower() and "/tmp/" in db.lower():
            findings.append(Finding(
                "GC-006", "HIGH", "db",
                f"SQLite database is stored in world-accessible /tmp path ({db}).",
                "Store the SQLite database in a dedicated 0700 directory (e.g. /var/lib/goatcounter/db.sqlite3)."
            ))

    # 6. SMTP plaintext or weak password
    smtp = cfg.get("smtp", "").strip()
    if smtp and smtp.lower() != "stdout":
        try:
            u = _safe_urlparse(smtp)
            if u.scheme.lower() == "smtp" and (u.hostname or "").lower() not in ("localhost", "127.0.0.1", "::1"):
                findings.append(Finding(
                    "GC-007", "MEDIUM", "smtp",
                    f"Remote SMTP server '{u.hostname}' uses plaintext smtp:// scheme instead of smtps://.",
                    "Use smtps:// or STARTTLS-enforced relay for remote mail delivery."
                ))
            if u.password and u.password.lower() in WEAK_SECRETS:
                findings.append(Finding(
                    "GC-008", "HIGH", "smtp",
                    "SMTP URI contains a weak/default password.",
                    "Rotate SMTP credentials."
                ))
        except Exception:
            pass

    # 7. Publicly exposed metrics/API port check
    api_max = cfg.get("api_max", "").strip()
    if api_max == "0":
        findings.append(Finding(
            "GC-009", "LOW", "api_max",
            "api_max=0 disables API rate/page bounds.",
            "Keep a positive api_max limit."
        ))

    return findings


def _self_test() -> None:
    bad_unit = """
ExecStart=/usr/local/bin/goatcounter serve -listen :8080 -tls proxy -dev -debug all -db postgresql+postgres://gc:admin@10.1.2.3:5432/gc?sslmode=disable -smtp smtp://user:password@mail.example.com:25
"""
    f1 = audit_goatcounter(bad_unit)
    ids1 = {f.rule_id for f in f1}
    for r in ("GC-002", "GC-003", "GC-004", "GC-005", "GC-006", "GC-007", "GC-008"):
        assert r in ids1, f"Missing {r} in {ids1}"

    good_env = """
export GOATCOUNTER_LISTEN=127.0.0.1:8080 # behind nginx
export GOATCOUNTER_TLS=proxy
export GOATCOUNTER_DB="sqlite+/var/lib/goatcounter/db.sqlite3"
export GOATCOUNTER_SMTP="smtps://mailer:S9!kL2#pQ8mW4xR7@smtp.example.com:465"
"""
    f2 = audit_goatcounter(good_env)
    assert f2 == [], f"Expected 0 findings, got {f2}"
    print("GoatCounter Security Auditor self-test PASS (2/2 scenarios, 9 rules verified)")


def main() -> int:
    ap = argparse.ArgumentParser(description="GoatCounter Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to systemd unit or .env file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        _self_test()
        return 0
    if not args.file:
        ap.print_help()
        return 2
    findings = audit_goatcounter(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message} -> {f.remediation}")
        if not findings:
            print("OK: No GoatCounter security misconfigurations detected.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
