#!/usr/bin/env python3
"""P07: SFTPGo JSON & .env File Server Security Auditor (V3)."""
import argparse
import json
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


def parse_env_text(text):
    env = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        env[k] = (_parse_env_value(v), lineno)
    return env


def _is_true(val):
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in ("1", "true", "yes", "on")


def _safe_int(val, default=0):
    if isinstance(val, bool):
        return int(val)
    try:
        return int(str(val).strip())
    except (ValueError, TypeError):
        return default


def audit_sftpgo(text, fmt="auto"):
    findings = []

    def add(sev, rule_id, key, msg, fix, line=None):
        findings.append({
            "severity": sev, "rule_id": rule_id, "key": key,
            "line": line, "message": msg, "remediation": fix,
        })

    stripped = text.lstrip()
    is_json = (fmt == "json") or (fmt == "auto" and stripped.startswith("{"))

    if is_json:
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            add("HIGH", "SFTPGO-PARSE", "json", f"Invalid JSON config: {exc}", "Fix JSON syntax errors.")
            return {"score": 50, "total_findings": 1, "findings": findings}
        if not isinstance(data, dict):
            add("HIGH", "SFTPGO-PARSE", "json", "Top-level SFTPGo config must be a JSON object.", "Provide a valid sftpgo.json object.")
            return {"score": 50, "total_findings": 1, "findings": findings}

        # 1. Defender brute-force protection
        common = data.get("common") if isinstance(data.get("common"), dict) else {}
        defender = common.get("defender") if isinstance(common.get("defender"), dict) else {}
        if not _is_true(defender.get("enabled", False)):
            add("HIGH", "SFTPGO-001", "common.defender.enabled",
                "Built-in Defender brute-force protection is disabled.",
                "Set common.defender.enabled = true with appropriate ban_time and threshold.")

        # 2. HTTP WebAdmin / WebClient bindings without TLS on public interface
        httpd = data.get("httpd") if isinstance(data.get("httpd"), dict) else {}
        bindings = httpd.get("bindings") if isinstance(httpd.get("bindings"), list) else []
        for idx, b in enumerate(bindings):
            if not isinstance(b, dict):
                continue
            addr = str(b.get("address", "")).strip()
            port = _safe_int(b.get("port", 0), 0)
            enable_https = _is_true(b.get("enable_https", False))
            enable_admin = _is_true(b.get("enable_web_admin", False))
            if port > 0 and addr in ("", "0.0.0.0", "::") and not enable_https:
                sev = "CRITICAL" if enable_admin else "HIGH"
                add(sev, "SFTPGO-002", f"httpd.bindings[{idx}]",
                    f"HTTP binding on '{addr or '0.0.0.0'}:{port}' serves {'WebAdmin + ' if enable_admin else ''}traffic over plaintext HTTP.",
                    "Enable enable_https=true with valid TLS certificates or bind strictly to 127.0.0.1 behind a TLS reverse proxy.")

        # 3. FTP plaintext listener without forced TLS
        ftpd = data.get("ftpd") if isinstance(data.get("ftpd"), dict) else {}
        ftp_bindings = ftpd.get("bindings") if isinstance(ftpd.get("bindings"), list) else []
        for idx, b in enumerate(ftp_bindings):
            if not isinstance(b, dict):
                continue
            port = _safe_int(b.get("port", 0), 0)
            tls_mode = _safe_int(b.get("tls_mode", 0), 0)
            if port > 0 and tls_mode == 0:
                add("CRITICAL", "SFTPGO-003", f"ftpd.bindings[{idx}].tls_mode",
                    "FTP listener allows plaintext credentials (tls_mode=0).",
                    "Set tls_mode=1 (explicit TLS required) or tls_mode=2 (implicit TLS), or disable FTP (port=0).")

        # 4. Data provider default admin password
        dp = data.get("data_provider") if isinstance(data.get("data_provider"), dict) else {}
        if _is_true(dp.get("create_default_admin", False)):
            add("MEDIUM", "SFTPGO-004", "data_provider.create_default_admin",
                "create_default_admin is true; ensure default admin credentials are rotated immediately.",
                "Disable create_default_admin after initial bootstrap.")

        # 5. KMS secrets encryption
        kms = data.get("kms") if isinstance(data.get("kms"), dict) else {}
        secrets = kms.get("secrets") if isinstance(kms.get("secrets"), dict) else {}
        if not secrets.get("url"):
            add("MEDIUM", "SFTPGO-005", "kms.secrets.url",
                "No KMS master key configured (kms.secrets.url empty); stored credentials use default local key.",
                "Configure a dedicated KMS master key (local key file with 0600 perms or cloud KMS).")

    else:
        env = parse_env_text(text)
        # 1. Default admin password in .env
        if "SFTPGO_DEFAULT_ADMIN_PASSWORD" in env:
            pw, ln = env["SFTPGO_DEFAULT_ADMIN_PASSWORD"]
            if len(pw) < 12 or pw.lower() in ("admin", "password", "sftpgo", "123456"):
                add("CRITICAL", "SFTPGO-ENV-001", "SFTPGO_DEFAULT_ADMIN_PASSWORD",
                    "SFTPGO_DEFAULT_ADMIN_PASSWORD is weak or shorter than 12 characters.",
                    "Use a strong >=16-character secret and remove it after initial bootstrap.", ln)
        # 2. Defender disabled
        if "SFTPGO_COMMON__DEFENDER__ENABLED" not in env or not _is_true(env["SFTPGO_COMMON__DEFENDER__ENABLED"][0]):
            add("HIGH", "SFTPGO-ENV-002", "SFTPGO_COMMON__DEFENDER__ENABLED",
                "SFTPGO_COMMON__DEFENDER__ENABLED is not enabled; SFTP/HTTP logins lack brute-force throttling.",
                "Set SFTPGO_COMMON__DEFENDER__ENABLED=true.",
                env["SFTPGO_COMMON__DEFENDER__ENABLED"][1] if "SFTPGO_COMMON__DEFENDER__ENABLED" in env else None)
        # 3. HTTP binding without HTTPS (skip if port explicitly set to 0)
        http_port = _safe_int(env.get("SFTPGO_HTTPD__BINDINGS__0__PORT", ("8080", None))[0], 8080)
        http_https = _is_true(env.get("SFTPGO_HTTPD__BINDINGS__0__ENABLE_HTTPS", ("false", None))[0])
        http_addr = env.get("SFTPGO_HTTPD__BINDINGS__0__ADDRESS", ("", None))[0]
        if http_port > 0 and not http_https and http_addr in ("", "0.0.0.0", "::"):
            add("HIGH", "SFTPGO-ENV-003", "SFTPGO_HTTPD__BINDINGS__0__ENABLE_HTTPS",
                "HTTPD binding 0 exposes WebAdmin/API on all interfaces without HTTPS.",
                "Set SFTPGO_HTTPD__BINDINGS__0__ENABLE_HTTPS=true or bind ADDRESS=127.0.0.1 (or disable with PORT=0).",
                env["SFTPGO_HTTPD__BINDINGS__0__ENABLE_HTTPS"][1] if "SFTPGO_HTTPD__BINDINGS__0__ENABLE_HTTPS" in env else None)
        # 4. Plaintext FTP
        ftp_port = _safe_int(env.get("SFTPGO_FTPD__BINDINGS__0__PORT", ("0", None))[0], 0)
        ftp_tls = _safe_int(env.get("SFTPGO_FTPD__BINDINGS__0__TLS_MODE", ("0", None))[0], 0)
        if ftp_port > 0 and ftp_tls == 0:
            add("CRITICAL", "SFTPGO-ENV-004", "SFTPGO_FTPD__BINDINGS__0__TLS_MODE",
                f"FTPD enabled on port {ftp_port} with plaintext TLS_MODE=0.",
                "Set SFTPGO_FTPD__BINDINGS__0__TLS_MODE=1 or disable FTPD (PORT=0).",
                env["SFTPGO_FTPD__BINDINGS__0__PORT"][1])

    score = max(0, 100 - sum({"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def run_self_test():
    bad_json = json.dumps({
        "common": {"defender": {"enabled": False}},
        "httpd": {"bindings": [{"port": 8080, "address": "", "enable_https": False, "enable_web_admin": True}]},
        "ftpd": {"bindings": [{"port": "2121", "tls_mode": "bad"}]},
        "data_provider": {"create_default_admin": True},
        "kms": {"secrets": {"url": ""}}
    })
    rj = audit_sftpgo(bad_json)
    assert {"SFTPGO-001", "SFTPGO-002", "SFTPGO-003", "SFTPGO-004", "SFTPGO-005"} == {f["rule_id"] for f in rj["findings"]}

    good_json = json.dumps({
        "common": {"defender": {"enabled": True}},
        "httpd": {"bindings": [{"port": "0", "address": "0.0.0.0", "enable_https": False, "enable_web_admin": True}]},
        "ftpd": {"bindings": [{"port": "0", "tls_mode": 0}]},
        "data_provider": {"create_default_admin": False},
        "kms": {"secrets": {"url": "local://key.bin"}}
    })
    rg = audit_sftpgo(good_json)
    assert rg["total_findings"] == 0 and rg["score"] == 100, f"Unexpected good_json findings: {rg}"

    bad_env = '''
SFTPGO_DEFAULT_ADMIN_PASSWORD="admin" # weak
SFTPGO_COMMON__DEFENDER__ENABLED=false
SFTPGO_HTTPD__BINDINGS__0__ADDRESS=0.0.0.0
SFTPGO_HTTPD__BINDINGS__0__ENABLE_HTTPS=false
SFTPGO_FTPD__BINDINGS__0__PORT=2121
SFTPGO_FTPD__BINDINGS__0__TLS_MODE=00
'''
    re_res = audit_sftpgo(bad_env)
    assert {"SFTPGO-ENV-001", "SFTPGO-ENV-002", "SFTPGO-ENV-003", "SFTPGO-ENV-004"} == {f["rule_id"] for f in re_res["findings"]}

    disabled_http_env = '''
SFTPGO_COMMON__DEFENDER__ENABLED=true
SFTPGO_HTTPD__BINDINGS__0__PORT=0
SFTPGO_HTTPD__BINDINGS__0__ENABLE_HTTPS=false
'''
    rd = audit_sftpgo(disabled_http_env)
    assert rd["total_findings"] == 0, f"Unexpected disabled_http_env findings: {rd}"
    print(f"SFTPGO AUDITOR SELF-TEST PASS (V3): bad_json={rj['total_findings']}, good_json=0, bad_env={re_res['total_findings']}, disabled_http=0")


def main():
    ap = argparse.ArgumentParser(description="Audit SFTPGo sftpgo.json or .env configuration.")
    ap.add_argument("file", nargs="?", help="Path to sftpgo.json or .env")
    ap.add_argument("--format", choices=("auto", "json", "env"), default="auto", help="Force input format")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.file:
        ap.error("Provide a config file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_sftpgo(fh.read(), fmt=args.format)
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
