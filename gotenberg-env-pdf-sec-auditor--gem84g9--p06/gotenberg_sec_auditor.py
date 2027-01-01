#!/usr/bin/env python3
"""P06: Gotenberg v8 PDF Microservice CLI / .env SSRF & Auth Security Auditor (V3)."""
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


def _parse_go_duration_seconds(val):
    s = val.strip().lower()
    if not s:
        return None
    if re.fullmatch(r"\d+", s):
        return float(s)
    units = {"ms": 0.001, "s": 1.0, "m": 60.0, "h": 3600.0}
    pos = 0
    total = 0.0
    for m in re.finditer(r"(\d+(?:\.\d+)?)(ms|s|m|h)", s):
        if m.start() != pos:
            return None
        total += float(m.group(1)) * units[m.group(2)]
        pos = m.end()
    return total if pos == len(s) and pos > 0 else None


def parse_env_or_flags(text):
    cfg = {}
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
                k = k.upper().replace("-", "_")
                cfg[k] = (v, lineno)
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            k = k.strip().upper().replace("-", "_")
            cfg[k] = (_parse_env_value(v), lineno)
    return cfg


def _is_true(val):
    return str(val).strip().lower() in ("1", "true", "yes", "on")


def audit_gotenberg(text):
    cfg = parse_env_or_flags(text)
    findings = []

    def add(sev, rule_id, key, msg, fix, line=None):
        findings.append({
            "severity": sev, "rule_id": rule_id, "key": key,
            "line": line, "message": msg, "remediation": fix,
        })

    # 1. Local file:// read (LFI via Chromium HTML-to-PDF)
    if "CHROMIUM_ALLOW_FILE_PROTOCOL" in cfg and _is_true(cfg["CHROMIUM_ALLOW_FILE_PROTOCOL"][0]):
        add("CRITICAL", "GOT-001", "CHROMIUM_ALLOW_FILE_PROTOCOL",
            "CHROMIUM_ALLOW_FILE_PROTOCOL is enabled; crafted HTML can read local container files via file://.",
            "Disable CHROMIUM_ALLOW_FILE_PROTOCOL (false) unless strictly isolated with no sensitive mounts.",
            cfg["CHROMIUM_ALLOW_FILE_PROTOCOL"][1])

    # 2. Chromium SSRF allow-list missing or wildcard
    if "CHROMIUM_ALLOW_LIST" not in cfg or not cfg["CHROMIUM_ALLOW_LIST"][0].strip():
        add("HIGH", "GOT-002", "CHROMIUM_ALLOW_LIST",
            "CHROMIUM_ALLOW_LIST is not set or empty; Chromium can fetch arbitrary internal/cloud-metadata URLs (SSRF).",
            "Set CHROMIUM_ALLOW_LIST to a strict regex matching only trusted asset domains (e.g., ^https://assets\\.example\\.com/).",
            cfg["CHROMIUM_ALLOW_LIST"][1] if "CHROMIUM_ALLOW_LIST" in cfg else None)
    else:
        val, ln = cfg["CHROMIUM_ALLOW_LIST"]
        sval = val.strip()
        if sval in (".*", "^.*$", ".+", "^.+$", "^https?://.*$", "^https?://.*", "^https?://.+", "^https?://.+$"):
            add("HIGH", "GOT-002B", "CHROMIUM_ALLOW_LIST",
                f"CHROMIUM_ALLOW_LIST='{val}' is an overly broad wildcard that permits SSRF to 169.254.169.254 / RFC1918.",
                "Narrow CHROMIUM_ALLOW_LIST to explicit trusted hostnames and set CHROMIUM_DENY_LIST.", ln)

    # 3. Insecure localhost TLS bypass
    if "CHROMIUM_ALLOW_INSECURE_LOCALHOST" in cfg and _is_true(cfg["CHROMIUM_ALLOW_INSECURE_LOCALHOST"][0]):
        add("MEDIUM", "GOT-003", "CHROMIUM_ALLOW_INSECURE_LOCALHOST",
            "CHROMIUM_ALLOW_INSECURE_LOCALHOST=true disables TLS certificate verification on localhost targets.",
            "Disable CHROMIUM_ALLOW_INSECURE_LOCALHOST in production.",
            cfg["CHROMIUM_ALLOW_INSECURE_LOCALHOST"][1])

    # 4. Basic Auth missing or weak
    auth_on = "API_ENABLE_BASIC_AUTH" in cfg and _is_true(cfg["API_ENABLE_BASIC_AUTH"][0])
    if not auth_on:
        add("HIGH", "GOT-004", "API_ENABLE_BASIC_AUTH",
            "API_ENABLE_BASIC_AUTH is not enabled; any reachable client can render PDFs or trigger webhooks.",
            "Enable API_ENABLE_BASIC_AUTH=true and configure strong GOTENBERG_API_BASIC_AUTH_USERNAME/PASSWORD.",
            cfg["API_ENABLE_BASIC_AUTH"][1] if "API_ENABLE_BASIC_AUTH" in cfg else None)
    else:
        user, uln = cfg.get("GOTENBERG_API_BASIC_AUTH_USERNAME", ("", None))
        if not user.strip():
            add("HIGH", "GOT-004C", "GOTENBERG_API_BASIC_AUTH_USERNAME",
                "Basic auth is enabled but GOTENBERG_API_BASIC_AUTH_USERNAME is missing or empty.",
                "Configure a non-empty GOTENBERG_API_BASIC_AUTH_USERNAME alongside a strong password.", uln)
        pw, ln = cfg.get("GOTENBERG_API_BASIC_AUTH_PASSWORD", ("", None))
        if len(pw) < 12 or pw.lower() in ("password", "gotenberg", "admin", "changeme", "123456"):
            add("CRITICAL", "GOT-004B", "GOTENBERG_API_BASIC_AUTH_PASSWORD",
                "Basic auth is enabled but GOTENBERG_API_BASIC_AUTH_PASSWORD is missing, weak, or < 12 chars.",
                "Use a randomly generated secret (>= 16 chars) injected from a secret manager.", ln)

    # 5. Webhook SSRF protection
    wh_disabled = "WEBHOOK_DISABLE" in cfg and _is_true(cfg["WEBHOOK_DISABLE"][0])
    if not wh_disabled and ("WEBHOOK_ALLOW_LIST" not in cfg or not cfg["WEBHOOK_ALLOW_LIST"][0].strip()):
        add("HIGH", "GOT-005", "WEBHOOK_ALLOW_LIST",
            "Webhooks are enabled without a non-empty WEBHOOK_ALLOW_LIST; callers can supply arbitrary internal callback URLs.",
            "Either set WEBHOOK_DISABLE=true or restrict WEBHOOK_ALLOW_LIST to trusted callback domains.",
            cfg["WEBHOOK_ALLOW_LIST"][1] if "WEBHOOK_ALLOW_LIST" in cfg else None)

    # 6. API timeout DoS guard (supports compound Go durations like 1m30s, 500ms)
    if "API_TIMEOUT" in cfg:
        val, ln = cfg["API_TIMEOUT"]
        sec = _parse_go_duration_seconds(val)
        if sec is not None and sec > 120.0:
            add("MEDIUM", "GOT-006", "API_TIMEOUT",
                f"API_TIMEOUT={val} ({sec:g}s) permits long-running Chromium/LibreOffice jobs that exhaust worker slots.",
                "Keep API_TIMEOUT <= 60s (default 30s) to mitigate rendering DoS.", ln)

    # 7. JavaScript execution in untrusted HTML
    if "CHROMIUM_DISABLE_JAVASCRIPT" not in cfg or not _is_true(cfg["CHROMIUM_DISABLE_JAVASCRIPT"][0]):
        add("LOW", "GOT-007", "CHROMIUM_DISABLE_JAVASCRIPT",
            "Chromium JavaScript execution is enabled by default; untrusted HTML can run infinite loops or probe local ports.",
            "Set CHROMIUM_DISABLE_JAVASCRIPT=true if rendering static/untrusted HTML templates.",
            cfg["CHROMIUM_DISABLE_JAVASCRIPT"][1] if "CHROMIUM_DISABLE_JAVASCRIPT" in cfg else None)

    score = max(0, 100 - sum({"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 5}[f["severity"]] for f in findings))
    return {"score": score, "total_findings": len(findings), "findings": findings}


def run_self_test():
    insecure = '''
--chromium-allow-file-protocol --chromium-allow-insecure-localhost --api-timeout=2m30s
CHROMIUM_ALLOW_LIST="^https?://.*" # wildcard
API_ENABLE_BASIC_AUTH=true
GOTENBERG_API_BASIC_AUTH_PASSWORD=gotenberg
WEBHOOK_ALLOW_LIST=
'''
    r1 = audit_gotenberg(insecure)
    rules1 = {f["rule_id"] for f in r1["findings"]}
    expected = {"GOT-001", "GOT-002B", "GOT-003", "GOT-004B", "GOT-004C", "GOT-005", "GOT-006", "GOT-007"}
    assert expected.issubset(rules1), f"Missing rules: {expected - rules1}"

    hardened = '''
CHROMIUM_ALLOW_FILE_PROTOCOL=false
CHROMIUM_ALLOW_LIST="^https://assets\\.example\\.com/" # strict
CHROMIUM_ALLOW_INSECURE_LOCALHOST=false
CHROMIUM_DISABLE_JAVASCRIPT=true
API_ENABLE_BASIC_AUTH=true
GOTENBERG_API_BASIC_AUTH_USERNAME=pdfsvc
GOTENBERG_API_BASIC_AUTH_PASSWORD=Sup3r!Strong#Rand0mKey99
WEBHOOK_DISABLE=true
API_TIMEOUT=1m30s
'''
    r2 = audit_gotenberg(hardened)
    assert r2["total_findings"] == 0 and r2["score"] == 100, f"Unexpected findings: {r2}"
    print(f"GOTENBERG AUDITOR SELF-TEST PASS (V3): insecure={r1['total_findings']} findings (score={r1['score']}), hardened=0 findings (score=100)")


def main():
    ap = argparse.ArgumentParser(description="Audit Gotenberg v8 CLI/env PDF security settings.")
    ap.add_argument("file", nargs="?", help="Path to .env or flags file")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    if not args.file:
        ap.error("Provide a config file path or --self-test")
    with open(args.file, "r", encoding="utf-8") as fh:
        res = audit_gotenberg(fh.read())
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
