#!/usr/bin/env python3
"""
P05: SilverBullet Self-Hosted PKM (.env) Security Auditor
Batch: 20270101-gem-74w8 (gem74w8)
"""
import argparse, json, re, sys
from pathlib import Path

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_PASS = {"", "admin", "password", "silverbullet", "changeme", "secret", "123456", "test"}

def parse_env(text: str) -> dict:
    env = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        line = re.sub(r"^export\s+", "", line)
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if v and v[0] == "'":
            end = v.find("'", 1)
            v = v[1:end] if end != -1 else v[1:]
        elif v and v[0] == '"':
            i, out = 1, []
            escapes = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}
            while i < len(v):
                if v[i] == "\\" and i + 1 < len(v):
                    out.append(escapes.get(v[i + 1], v[i + 1]))
                    i += 2
                    continue
                if v[i] == '"':
                    break
                out.append(v[i])
                i += 1
            v = "".join(out)
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        env[k] = v
    return env


def audit_env(env: dict) -> list:
    findings = []
    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    host = env.get("SB_HOSTNAME", "127.0.0.1").strip().strip("[]").lower()
    exposed = host not in LOOPBACK
    user_spec = env.get("SB_USER", "").strip()
    auth_tok = env.get("SB_AUTH_TOKEN", "").strip()

    if exposed and not user_spec and not auth_tok:
        add("SB-EXPOSED-NOAUTH", "CRITICAL", f"SB_HOSTNAME='{host}' exposes SilverBullet without SB_USER or SB_AUTH_TOKEN.",
            "Bind SB_HOSTNAME=127.0.0.1 behind an authenticating reverse proxy or configure strong SB_USER.")

    if user_spec:
        pw = user_spec.split(":", 1)[1] if ":" in user_spec else ""
        if pw.lower() in WEAK_PASS or len(pw) < 12:
            add("SB-WEAK-USER-PASS", "CRITICAL", "SB_USER password is missing, weak, or < 12 chars.",
                "Use a >= 16-char random password in SB_USER=user:password.")

    if auth_tok and (auth_tok.lower() in WEAK_PASS or len(auth_tok) < 24):
        add("SB-WEAK-AUTH-TOKEN", "HIGH", f"SB_AUTH_TOKEN is weak or < 24 chars (len={len(auth_tok)}).",
            "Generate a >= 32-char CSPRNG token for SB_AUTH_TOKEN.")

    if env.get("SB_SHELL_BACKEND", "local").strip().lower() == "local" and exposed:
        add("SB-SHELL-EXPOSED", "CRITICAL", "SB_SHELL_BACKEND=local allows arbitrary host shell execution on exposed instance.",
            "Set SB_SHELL_BACKEND=off unless strictly isolated behind strong auth.")

    try:
        lockout = int(env.get("SB_LOCKOUT_LIMIT", "10"))
        if lockout <= 0:
            add("SB-NO-LOCKOUT", "HIGH", f"SB_LOCKOUT_LIMIT={lockout} disables brute-force login lockout.",
                "Set SB_LOCKOUT_LIMIT to a positive integer (e.g., 5–10).")
    except ValueError:
        add("SB-INVALID-LOCKOUT", "MEDIUM", "SB_LOCKOUT_LIMIT is not a valid integer.", "Set SB_LOCKOUT_LIMIT=10.")

    if env.get("SB_LOG_LEVEL", "info").strip().lower() == "debug":
        add("SB-DEBUG-LOG", "LOW", "SB_LOG_LEVEL=debug may log sensitive auth/note metadata.",
            "Use SB_LOG_LEVEL=info or warn in production.")

    if env.get("SB_ALLOW_UNSAFE_HTML", "false").strip().lower() in {"true", "1"}:
        add("SB-UNSAFE-HTML", "HIGH", "SB_ALLOW_UNSAFE_HTML=true increases stored XSS risk in rendered notes.",
            "Set SB_ALLOW_UNSAFE_HTML=false.")

    return findings

def self_test() -> int:
    insecure = """
SB_HOSTNAME=0.0.0.0
SB_USER="admin:password" # weak
SB_AUTH_TOKEN=short
SB_SHELL_BACKEND=local
SB_LOCKOUT_LIMIT=0
SB_LOG_LEVEL=debug
SB_ALLOW_UNSAFE_HTML=true
"""
    hardened = """
SB_HOSTNAME=127.0.0.1
SB_USER=pkmauth:K9xR4mQ7vL2pZ8wN5yB3
SB_AUTH_TOKEN=9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d
SB_SHELL_BACKEND=off
SB_LOCKOUT_LIMIT=5
SB_LOG_LEVEL=info
SB_ALLOW_UNSAFE_HTML=false
"""
    f_bad = audit_env(parse_env(insecure))
    f_good = audit_env(parse_env(hardened))
    assert len(f_bad) == 6, f"Expected 6, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"SILVERBULLET SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0

def main():
    ap = argparse.ArgumentParser(description="SilverBullet .env Security Auditor")
    ap.add_argument("env_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test: sys.exit(self_test())
    if not args.env_file: ap.error("Provide .env path or --self-test")
    try:
        text = Path(args.env_file).read_text(encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr); sys.exit(2)
    findings = audit_env(parse_env(text))
    if args.json: print(json.dumps(findings, indent=2))
    else:
        for f in findings: print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)

if __name__ == "__main__":
    main()
