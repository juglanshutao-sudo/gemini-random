#!/usr/bin/env python3
"""P10: Duplicati .env / CLI Backup Encryption & Web UI Security Auditor (V3)."""
import argparse
import json
import re
import sys


def _parse_env_value(raw_v):
    v = raw_v.strip()
    if not v:
        return ""
    if v[0] in ("'", '"'):
        quote = v[0]
        buf = []
        i = 1
        while i < len(v):
            ch = v[i]
            if quote == '"' and ch == "\\" and i + 1 < len(v):
                buf.append(v[i + 1])
                i += 2
                continue
            if ch == quote:
                return "".join(buf)
            buf.append(ch)
            i += 1
        return "".join(buf)
    if "#" in v:
        v = v.split("#", 1)[0].strip()
    return v


def parse_config(text):
    env = {}
    flags = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if line.startswith("--"):
            for tok in re.findall(r"--[a-zA-Z0-9_-]+(?:=(?:\"(?:\\.|[^\"\\])*\"|'[^']*'|[^\s]+))?", line):
                if "=" in tok:
                    k, v = tok[2:].split("=", 1)
                    v = _parse_env_value(v)
                else:
                    k, v = tok[2:], "true"
                flags[k.lower()] = (v, lineno)
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            k = k.strip()
            env[k.upper()] = (_parse_env_value(v), lineno)
    return env, flags


def _is_true(val):
    return str(val).strip().lower() in ("1", "true", "yes", "on")


def _strip_iface_host(iface):
    s = iface.strip().lower()
    if s.startswith("[") and "]" in s:
        return s[1:s.index("]")]
    if s.count(":") == 1:
        return s.split(":", 1)[0]
    return s


def audit_duplicati(text):
    env, flags = parse_config(text)
    findings = []

    def add(sev, rule_id, key, msg, fix, line=None):
        findings.append({
            "severity": sev, "rule_id": rule_id, "key": key,
            "line": line, "message": msg, "remediation": fix,
        })

    # 1. Backup encryption disabled
    if "no-encryption" in flags and _is_true(flags["no-encryption"][0]):
        add("CRITICAL", "DUP-001", "--no-encryption",
            "Backup encryption is disabled (--no-encryption); remote storage holds plaintext backups.",
            "Remove --no-encryption and configure a strong AES-256 passphrase.", flags["no-encryption"][1])

    # 2. Weak passphrase
    if "passphrase" in flags:
        pw, ln = flags["passphrase"]
        if len(pw) < 14 or pw.lower() in ("password", "backup", "duplicati", "12345678"):
            add("CRITICAL", "DUP-002", "--passphrase",
                "Backup --passphrase is weak or shorter than 14 characters.",
                "Use a high-entropy passphrase (>=16 chars) stored in a password manager.", ln)

    # 3. Exposed web UI interface (strips optional :port)
    iface, ln_if = env.get("DUPLICATI__WEBSERVICE_INTERFACE", ("loopback", None))
    iface_host = _strip_iface_host(iface)
    if iface_host in ("any", "*", "0.0.0.0", "::"):
        add("HIGH", "DUP-003", "DUPLICATI__WEBSERVICE_INTERFACE",
            f"Web UI binds to '{iface}' (all network interfaces); backup jobs & restore access are network-exposed.",
            "Bind DUPLICATI__WEBSERVICE_INTERFACE=loopback and access via SSH tunnel or authenticated reverse proxy.", ln_if)

    # 4. Missing or weak webservice password
    if "DUPLICATI__WEBSERVICE_PASSWORD" not in env:
        add("HIGH", "DUP-004", "DUPLICATI__WEBSERVICE_PASSWORD",
            "DUPLICATI__WEBSERVICE_PASSWORD is not set; local or remote callers may access the Web UI without a password.",
            "Set a strong DUPLICATI__WEBSERVICE_PASSWORD (>=12 chars).", None)
    else:
        pw, ln = env["DUPLICATI__WEBSERVICE_PASSWORD"]
        if len(pw) < 12 or pw.lower() in ("password", "admin", "duplicati"):
            add("HIGH", "DUP-004B", "DUPLICATI__WEBSERVICE_PASSWORD",
                "DUPLICATI__WEBSERVICE_PASSWORD is weak or shorter than 12 characters.",
                "Use a strong randomly generated password (>=12 chars).", ln)

    # 5. Settings DB encryption disabled or missing/weak key
    if "DUPLICATI__DISABLE_DB_ENCRYPTION" in env and _is_true(env["DUPLICATI__DISABLE_DB_ENCRYPTION"][0]):
        add("HIGH", "DUP-005", "DUPLICATI__DISABLE_DB_ENCRYPTION",
            "Local settings DB encryption is disabled; cloud credentials & backup passphrases are stored unencrypted in SQLite.",
            "Set DUPLICATI__DISABLE_DB_ENCRYPTION=false and provide SETTINGS_ENCRYPTION_KEY.",
            env["DUPLICATI__DISABLE_DB_ENCRYPTION"][1])
    elif "SETTINGS_ENCRYPTION_KEY" in env:
        if len(env["SETTINGS_ENCRYPTION_KEY"][0]) < 16:
            add("MEDIUM", "DUP-005B", "SETTINGS_ENCRYPTION_KEY",
                "SETTINGS_ENCRYPTION_KEY is shorter than 16 characters.",
                "Use a >=24-character random key.", env["SETTINGS_ENCRYPTION_KEY"][1])
    elif "DUPLICATI__DISABLE_DB_ENCRYPTION" in env and not _is_true(env["DUPLICATI__DISABLE_DB_ENCRYPTION"][0]):
        add("MEDIUM", "DUP-005C", "SETTINGS_ENCRYPTION_KEY",
            "DUPLICATI__DISABLE_DB_ENCRYPTION=false is set, but SETTINGS_ENCRYPTION_KEY is missing.",
            "Provide a strong SETTINGS_ENCRYPTION_KEY (>=24 chars) via secret manager.",
            env["DUPLICATI__DISABLE_DB_ENCRYPTION"][1])

    # 6. Wildcard allowed hostnames (including comma-separated lists)
    if "DUPLICATI__WEBSERVICE_ALLOWED_HOSTNAMES" in env:
        val, ln = env["DUPLICATI__WEBSERVICE_ALLOWED_HOSTNAMES"]
        hosts = [h.strip() for h in val.split(",") if h.strip()]
        if "*" in hosts:
            add("MEDIUM", "DUP-006", "DUPLICATI__WEBSERVICE_ALLOWED_HOSTNAMES",
                f"DUPLICATI__WEBSERVICE_ALLOWED_HOSTNAMES='{val}' includes '*' disabling Host-header validation (DNS rebinding risk).",
                "List explicit trusted hostnames (e.g., backup.internal.example) without '*'.", ln)

    # 7. TLS certificate verification bypass
    if "accept-any-ssl-certificate" in flags and _is_true(flags["accept-any-ssl-certificate"][0]):
        add("HIGH", "DUP-007", "--accept-any-ssl-certificate",
            "--accept-any-ssl-certificate disables TLS verification for remote backup targets (MITM risk).",
            "Remove --accept-any-ssl-certificate and pin the server certificate via --accept-specified-ssl-hash.",
            flags["accept-any-ssl-certificate"][1])

    score = max(0, 100 - sum({"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def run_self_test():
    insecure = '''
DUPLICATI__WEBSERVICE_INTERFACE="0.0.0.0:8200" # exposed
DUPLICATI__WEBSERVICE_PASSWORD=duplicati
DUPLICATI__DISABLE_DB_ENCRYPTION=false
DUPLICATI__WEBSERVICE_ALLOWED_HOSTNAMES=backup.local, *
--no-encryption --accept-any-ssl-certificate --passphrase="short\\"pw"
'''
    r1 = audit_duplicati(insecure)
    rules1 = {f["rule_id"] for f in r1["findings"]}
    expected = {"DUP-001", "DUP-002", "DUP-003", "DUP-004B", "DUP-005C", "DUP-006", "DUP-007"}
    assert expected.issubset(rules1), f"Missing rules: {expected - rules1}"

    hardened = '''
DUPLICATI__WEBSERVICE_INTERFACE=loopback
DUPLICATI__WEBSERVICE_PASSWORD=Str0ng!Backup#UiPass99
DUPLICATI__DISABLE_DB_ENCRYPTION=false
SETTINGS_ENCRYPTION_KEY=R4nd0mKey!ForSettingsDbEncryption2027
DUPLICATI__WEBSERVICE_ALLOWED_HOSTNAMES=backup.internal.local
--passphrase="Vault#\\"Encrypted\\"!BackupPassphrase2027"
'''
    r2 = audit_duplicati(hardened)
    assert r2["total_findings"] == 0 and r2["score"] == 100, f"Unexpected findings: {r2}"
    print(f"DUPLICATI AUDITOR SELF-TEST PASS (V3): insecure={r1['total_findings']} findings (score={r1['score']}), hardened=0 findings (score=100)")


def main():
    ap = argparse.ArgumentParser(description="Audit Duplicati .env / CLI backup security configuration.")
    ap.add_argument("file", nargs="?", help="Path to .env or CLI flags file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.file:
        ap.error("Provide a config file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_duplicati(fh.read())
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Score: {res['score']}/100 | Findings: {res['total_findings']}")
        for f in res["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
            print(f"  Fix: {f['remediation']}")
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]):
        sys.exit(1)


if __name__ == "__main__":
    main()
