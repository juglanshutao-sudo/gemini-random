#!/usr/bin/env python3
"""LLDAP (lldap_config.toml / .env) Authentication Security Auditor (offline)."""
import argparse
import json
import math
import re
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlparse

WEAK_PLACEHOLDERS = {
    "replace_with_random",
    "replace_me",
    "changeme",
    "password",
    "admin",
    "secret",
    "super_secret_jwt",
    "lldap",
}


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def parse_dotenv(text: str) -> dict[str, str]:
    env: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if re.match(r"^export\s+", line):
            line = re.sub(r"^export\s+", "", line, count=1).strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if not k or not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", k):
            continue
        if len(v) >= 2 and v[0] in ('"', "'"):
            q = v[0]
            out, i, esc = [], 1, False
            while i < len(v):
                c = v[i]
                if esc:
                    out.append(c)
                    esc = False
                elif c == "\\" and q == '"':
                    esc = True
                elif c == q:
                    break
                else:
                    out.append(c)
                i += 1
            env[k] = "".join(out)
        else:
            env[k] = re.split(r"\s+#", v, maxsplit=1)[0].strip()
    return env


def is_loopback(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    return h in {"localhost", "127.0.0.1", "::1"} or h.startswith("127.")


def load_config(text: str, is_env: bool = False, strict_toml: bool = False) -> dict:
    if not is_env:
        try:
            return tomllib.loads(text)
        except tomllib.TOMLDecodeError:
            if strict_toml or not re.search(r"^(?:export\s+)?LLDAP_[A-Z0-9_]+\s*=", text, re.MULTILINE):
                raise
    env = parse_dotenv(text)
    cfg: dict = {}
    mapping = {
        "LLDAP_JWT_SECRET": "jwt_secret",
        "LLDAP_KEY_SEED": "key_seed",
        "LLDAP_LDAP_USER_PASS": "ldap_user_pass",
        "LLDAP_LDAP_HOST": "ldap_host",
        "LLDAP_HTTP_HOST": "http_host",
        "LLDAP_HTTP_URL": "http_url",
        "LLDAP_VERBOSE": "verbose",
        "LLDAP_FORCE_LDAP_USER_PASS_RESET": "force_ldap_user_pass_reset",
        "LLDAP_DATABASE_URL": "database_url",
    }
    for ek, ck in mapping.items():
        if ek in env:
            v = env[ek]
            if ck == "verbose":
                cfg[ck] = v.lower() in {"true", "1", "yes"}
            else:
                cfg[ck] = v
    if "LLDAP_LDAPS_OPTIONS__ENABLED" in env:
        cfg["ldaps_options"] = {"enabled": env["LLDAP_LDAPS_OPTIONS__ENABLED"].lower() in {"true", "1", "yes"}}
    if "LLDAP_SMTP_OPTIONS__ENABLE_PASSWORD_RESET" in env:
        cfg["smtp_options"] = {
            "enable_password_reset": env["LLDAP_SMTP_OPTIONS__ENABLE_PASSWORD_RESET"].lower() in {"true", "1", "yes"},
            "smtp_encryption": env.get("LLDAP_SMTP_OPTIONS__SMTP_ENCRYPTION", "NONE"),
        }
    return cfg


def audit_lldap(cfg: dict) -> list[dict]:
    findings: list[dict] = []

    def add(rule_id: str, severity: str, key: str, msg: str, fix: str):
        findings.append({"rule_id": rule_id, "severity": severity, "key": key, "message": msg, "remediation": fix})

    # 1. jwt_secret
    jwt = str(cfg.get("jwt_secret", "")).strip()
    if not jwt or jwt.lower() in WEAK_PLACEHOLDERS or "replace" in jwt.lower() or len(jwt) < 32 or shannon_entropy(jwt) < 3.0:
        add("LLDAP-001", "CRITICAL", "jwt_secret",
            "jwt_secret is missing, default/placeholder, short (<32 chars), or low entropy.",
            "Generate a random >=32-byte secret (e.g. `openssl rand -base64 32`).")

    # 2. key_seed
    seed = str(cfg.get("key_seed", "")).strip()
    if not seed or seed.lower() in WEAK_PLACEHOLDERS or "replace" in seed.lower() or len(seed) < 24 or shannon_entropy(seed) < 3.0:
        add("LLDAP-002", "CRITICAL", "key_seed",
            "key_seed is missing, placeholder, short (<24 chars), or low entropy (weakens password/DB encryption).",
            "Set key_seed to a unique >=32-char random value and back it up securely.")

    # 3. ldap_user_pass
    upass = str(cfg.get("ldap_user_pass", "")).strip()
    if upass and (upass.lower() in WEAK_PLACEHOLDERS or len(upass) < 12):
        add("LLDAP-003", "HIGH", "ldap_user_pass",
            "Admin ldap_user_pass is a default/weak password (<12 chars).",
            "Use a strong unique admin password (>=16 chars) or remove after initial bootstrap.")

    # 4. force_ldap_user_pass_reset
    force_reset = cfg.get("force_ldap_user_pass_reset", False)
    if str(force_reset).strip().lower() in {"true", "always", "1"}:
        add("LLDAP-004", "MEDIUM", "force_ldap_user_pass_reset",
            "force_ldap_user_pass_reset is enabled; admin password resets to config value on every restart.",
            "Set force_ldap_user_pass_reset = false after completing recovery.")

    # 5. Plaintext LDAP on non-loopback
    ldap_host = str(cfg.get("ldap_host", "0.0.0.0")).strip()
    ldaps_enabled = bool((cfg.get("ldaps_options") or {}).get("enabled", False))
    if not is_loopback(ldap_host) and not ldaps_enabled:
        add("LLDAP-005", "HIGH", "ldaps_options.enabled",
            f"LDAP listens on non-loopback '{ldap_host}' with LDAPS disabled (credentials traverse in cleartext).",
            "Bind ldap_host = '127.0.0.1' or enable ldaps_options.enabled = true with valid TLS certs.")

    # 6. http_url plaintext HTTP on non-loopback
    http_url = str(cfg.get("http_url", "")).strip()
    if http_url:
        try:
            u = urlparse(http_url)
            if u.scheme == "http" and not is_loopback(u.hostname or ""):
                add("LLDAP-006", "HIGH", "http_url",
                    f"http_url '{http_url}' uses plaintext HTTP on non-loopback host.",
                    "Terminate TLS in front of LLDAP and set http_url = 'https://<your-domain>'.")
        except ValueError:
            add("LLDAP-006", "MEDIUM", "http_url", "http_url is malformed.", "Provide a valid https:// URL.")

    # 7. verbose logging in production
    if bool(cfg.get("verbose", False)):
        add("LLDAP-007", "LOW", "verbose",
            "verbose = true logs detailed authentication and query metadata.",
            "Set verbose = false in production environments.")

    # 8. SMTP password reset without TLS
    smtp = cfg.get("smtp_options") or {}
    if bool(smtp.get("enable_password_reset", False)):
        enc = str(smtp.get("smtp_encryption", "NONE")).strip().upper()
        if enc not in {"TLS", "STARTTLS"}:
            add("LLDAP-008", "HIGH", "smtp_options.smtp_encryption",
                f"Password reset emails enabled with insecure smtp_encryption='{enc}'.",
                "Set smtp_encryption = 'TLS' or 'STARTTLS'.")

    # 9. Database URL weak credentials
    db_url = str(cfg.get("database_url", "")).strip()
    if db_url and not db_url.startswith("sqlite:"):
        try:
            du = urlparse(db_url)
            if du.password and (du.password.lower() in WEAK_PLACEHOLDERS or len(du.password) < 12):
                add("LLDAP-009", "HIGH", "database_url",
                    "database_url embeds a weak database password (<12 chars or placeholder).",
                    "Rotate database credentials to a strong >=16-char password.")
        except ValueError:
            add("LLDAP-009", "MEDIUM", "database_url",
                "database_url is malformed and could not be parsed.",
                "Provide a valid RFC 3986 database connection URI.")

    return findings


def summarize(findings: list[dict]) -> dict:
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] += 1
    score = max(0, 100 - counts["CRITICAL"] * 30 - counts["HIGH"] * 18 - counts["MEDIUM"] * 10 - counts["LOW"] * 4)
    return {"score": score, "counts": counts, "total_findings": len(findings), "findings": findings}


def run_self_test() -> None:
    bad_toml = """
    verbose = true
    ldap_host = "0.0.0.0"
    http_url = "http://auth.example.com"
    jwt_secret = "REPLACE_WITH_RANDOM"
    key_seed = "changeme"
    ldap_user_pass = "password"
    force_ldap_user_pass_reset = "always"
    database_url = "postgres://lldap:password@db:5432/lldap"
    [ldaps_options]
    enabled = false
    [smtp_options]
    enable_password_reset = true
    smtp_encryption = "NONE"
    """
    r_bad = summarize(audit_lldap(load_config(bad_toml)))
    ids = {f["rule_id"] for f in r_bad["findings"]}
    expected = {f"LLDAP-00{i}" for i in range(1, 10)}
    assert expected == ids, f"Expected {expected}, got {ids}"

    good_toml = """
    verbose = false
    ldap_host = "127.0.0.1"
    http_url = "https://auth.internal.example"
    jwt_secret = "k9M!pQ2xL7vN4bR8cT1wY6zA3dF5gH0j"
    key_seed = "Z8x!cV2bN7mK4jH9gF1dS6aP3oI5uY0t"
    ldap_user_pass = "Very$trongAdminPass9876!"
    force_ldap_user_pass_reset = false
    database_url = "sqlite:///data/users.db?mode=rwc"
    [ldaps_options]
    enabled = true
    [smtp_options]
    enable_password_reset = true
    smtp_encryption = "STARTTLS"
    """
    r_good = summarize(audit_lldap(load_config(good_toml)))
    assert r_good["total_findings"] == 0 and r_good["score"] == 100

    # Also test .env parsing
    env_bad = 'export LLDAP_JWT_SECRET="short"\nLLDAP_LDAP_HOST=0.0.0.0\nLLDAP_LDAPS_OPTIONS__ENABLED=false\n'
    r_env = summarize(audit_lldap(load_config(env_bad, is_env=True)))
    assert {"LLDAP-001", "LLDAP-002", "LLDAP-005"}.issubset({f["rule_id"] for f in r_env["findings"]})
    print(f"LLDAP SELF-TEST PASS: bad_findings={r_bad['total_findings']} (score={r_bad['score']}), good_findings={r_good['total_findings']} (score={r_good['score']})")


def main() -> int:
    parser = argparse.ArgumentParser(description="LLDAP TOML/.env Security Auditor")
    parser.add_argument("config_file", nargs="?", help="Path to lldap_config.toml or .env")
    parser.add_argument("--env", action="store_true", help="Force .env parsing mode")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        parser.error("Provide a config file path or --self-test")

    p = Path(args.config_file)
    is_env = args.env or p.name.endswith(".env") or p.name == ".env"
    strict_toml = p.suffix.lower() == ".toml" and not args.env
    try:
        raw_text = p.read_text(encoding="utf-8")
        cfg = load_config(raw_text, is_env=is_env, strict_toml=strict_toml)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        print(f"Error loading {args.config_file}: {exc}", file=sys.stderr)
        return 1
    report = summarize(audit_lldap(cfg))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"LLDAP Security Score: {report['score']}/100 ({report['total_findings']} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
    return 2 if report["counts"]["CRITICAL"] or report["counts"]["HIGH"] else 0


if __name__ == "__main__":
    sys.exit(main())
