#!/usr/bin/env python3
"""EspoCRM config.php offline security configuration auditor (Batch 82 P05)."""
import argparse
import json
import re
import sys
from pathlib import Path

WEAK_SECRETS = {"", "password", "admin", "123456", "espocrm", "changeme", "secret", "test"}


def strip_php_comments(src: str) -> str:
    """Strip PHP //, #, and /* ... */ comments while preserving string literals."""
    out = []
    i, n = 0, len(src)
    in_quote = None
    while i < n:
        ch = src[i]
        if in_quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(src[i + 1])
                i += 2
                continue
            if ch == in_quote:
                in_quote = None
            i += 1
        else:
            if ch in ("'", '"'):
                in_quote = ch
                out.append(ch)
                i += 1
            elif ch == "/" and i + 1 < n and src[i + 1] == "/":
                while i < n and src[i] != "\n":
                    i += 1
            elif ch == "#":
                while i < n and src[i] != "\n":
                    i += 1
            elif ch == "/" and i + 1 < n and src[i + 1] == "*":
                i += 2
                while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                    i += 1
                i += 2
            else:
                out.append(ch)
                i += 1
    return "".join(out)


def _unescape_php_str(s: str, quote: str) -> str:
    return s.replace("\\" + quote, quote).replace("\\\\", "\\")


def parse_php_nested_kv(src: str) -> dict:
    """Bracket/array-depth-aware parser preserving dotted paths (e.g. database.password)."""
    clean = strip_php_comments(src)
    kv = {}
    stack = []  # list of (close_char, section_name_or_None)
    i, n = 0, len(clean)
    str_re = re.compile(r"""(?:'((?:\\.|[^'\\])*)'|"((?:\\.|[^"\\])*)")""")
    scalar_re = re.compile(r"""^(true|false|null|-?\d+(?:\.\d+)?)\b""", re.IGNORECASE)

    def skip_ws(idx):
        while idx < n and clean[idx].isspace():
            idx += 1
        return idx

    while i < n:
        ch = clean[i]
        if ch in ("'", '"'):
            m = str_re.match(clean, i)
            if not m:
                i += 1
                continue
            key = _unescape_php_str(m.group(1), "'") if m.group(1) is not None else _unescape_php_str(m.group(2), '"')
            j = skip_ws(m.end())
            if clean[j:j + 2] == "=>":
                j = skip_ws(j + 2)
                prefix = [name for _, name in stack if name]
                full_key = ".".join(prefix + [key])
                if j < n and clean[j] == "[":
                    stack.append(("]", key))
                    i = j + 1
                    continue
                if clean[j:j + 5].lower() == "array":
                    k = skip_ws(j + 5)
                    if k < n and clean[k] == "(":
                        stack.append((")", key))
                        i = k + 1
                        continue
                vm = str_re.match(clean, j)
                if vm:
                    val = _unescape_php_str(vm.group(1), "'") if vm.group(1) is not None else _unescape_php_str(vm.group(2), '"')
                    kv[full_key] = val
                    i = vm.end()
                    continue
                sm = scalar_re.match(clean[j:])
                if sm:
                    raw = sm.group(1).lower()
                    if raw == "true":
                        val = True
                    elif raw == "false":
                        val = False
                    elif raw == "null":
                        val = None
                    else:
                        val = float(raw) if "." in raw else int(raw)
                    kv[full_key] = val
                    i = j + sm.end()
                    continue
            i = m.end()
        elif ch == "[":
            stack.append(("]", None))
            i += 1
        elif ch == "(":
            stack.append((")", None))
            i += 1
        elif ch in ("]", ")"):
            if stack and stack[-1][0] == ch:
                stack.pop()
            i += 1
        else:
            i += 1
    return kv


def audit_espocrm_config(src: str) -> dict:
    cfg = parse_php_nested_kv(src)
    findings = []

    def add(rule_id: str, severity: str, key: str, message: str, remediation: str):
        findings.append({
            "id": rule_id,
            "severity": severity,
            "key": key,
            "message": message,
            "remediation": remediation,
        })

    site_url = str(cfg.get("siteUrl", "")).strip()
    if site_url and site_url.lower().startswith("http://"):
        add("ESPO-001", "HIGH", "siteUrl",
            f"siteUrl uses plaintext HTTP ({site_url})",
            "Set siteUrl to an https:// URL behind TLS termination.")

    salt = str(cfg.get("passwordSalt", ""))
    if not salt or salt.lower() in WEAK_SECRETS or len(salt) < 12:
        add("ESPO-002", "CRITICAL", "passwordSalt",
            "passwordSalt is missing, default, or shorter than 12 characters",
            "Configure a high-entropy random passwordSalt (>= 16 chars) during installation.")

    crypt_key = str(cfg.get("cryptKey", ""))
    if not crypt_key or crypt_key.lower() in WEAK_SECRETS or len(crypt_key) < 16:
        add("ESPO-003", "CRITICAL", "cryptKey",
            "cryptKey is missing, weak, or shorter than 16 characters",
            "Generate a 32-char cryptographically random hex cryptKey.")

    if "database.password" in cfg:
        db_pass = str(cfg["database.password"])
        if db_pass.lower() in WEAK_SECRETS or len(db_pass) < 10:
            add("ESPO-004", "CRITICAL", "database.password",
                "Database password is empty, weak, or shorter than 10 characters",
                "Use a unique high-entropy database password (>= 16 chars).")

    log_level = str(cfg.get("logger.level", "")).upper()
    if log_level == "DEBUG":
        add("ESPO-005", "MEDIUM", "logger.level",
            "Logger level is set to DEBUG, risking credential/PII leakage in logs",
            "Set logger.level to WARNING or ERROR in production.")

    if cfg.get("useCache") is False:
        add("ESPO-006", "LOW", "useCache",
            "useCache is disabled (false), degrading performance and increasing DoS exposure",
            "Enable useCache => true in production.")

    if cfg.get("restrictedMode") is False:
        add("ESPO-007", "MEDIUM", "restrictedMode",
            "restrictedMode is explicitly disabled, allowing unrestricted admin system changes",
            "Enable restrictedMode => true for hardened multi-admin deployments.")

    token_life = cfg.get("authTokenLifetime")
    if isinstance(token_life, (int, float)) and not isinstance(token_life, bool) and (token_life == 0 or token_life > 24):
        add("ESPO-008", "MEDIUM", "authTokenLifetime",
            f"authTokenLifetime is overly permissive ({token_life} hours)",
            "Set authTokenLifetime to a bounded value (e.g. 8-12 hours).")

    idle_time = cfg.get("authTokenMaxIdleTime")
    if isinstance(idle_time, (int, float)) and not isinstance(idle_time, bool) and (idle_time == 0 or idle_time > 8):
        add("ESPO-009", "MEDIUM", "authTokenMaxIdleTime",
            f"authTokenMaxIdleTime is overly permissive ({idle_time} hours)",
            "Set authTokenMaxIdleTime to <= 4 hours.")

    if cfg.get("useWebSocket") is True and str(cfg.get("webSocketUrl", "")).lower().startswith("ws://"):
        add("ESPO-010", "HIGH", "webSocketUrl",
            "WebSocket enabled with unencrypted ws:// endpoint",
            "Use wss:// for webSocketUrl behind TLS.")

    score = max(0, 100 - sum({"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}[f["severity"]] for f in findings))
    return {"parsed_keys": len(cfg), "score": score, "findings": findings}


def self_test():
    insecure = """<?php
    // EspoCRM insecure config
    return [
        'siteUrl' => 'http://crm.example.local',
        'passwordSalt' => 'short',
        'cryptKey' => 'changeme',
        'database' => [
            'host' => 'localhost',
            'password' => '123456',
        ],
        'smtp' => [
            'password' => 'VeryStrongSmtpPassword!2027',
        ],
        'logger' => [
            'level' => 'DEBUG', // debug mode
        ],
        'useCache' => false,
        'restrictedMode' => false,
        'authTokenLifetime' => 0,
        'authTokenMaxIdleTime' => 48,
        'useWebSocket' => true,
        'webSocketUrl' => 'ws://crm.example.local:8080',
    ];
    """
    r_bad = audit_espocrm_config(insecure)
    ids_bad = {f["id"] for f in r_bad["findings"]}
    expected = {f"ESPO-0{i:02d}" for i in range(1, 11)}
    assert ids_bad == expected, f"Expected {expected}, got {ids_bad}"

    hardened = r"""<?php
    /* 'siteUrl' => 'http://commented.out' */
    return [
        'siteUrl' => 'https://crm.example.com',
        'passwordSalt' => 'a8f3e9d2c1b4a7f0e6d5',
        'cryptKey' => '9f8e7d6c5b4a39281716253445566778',
        'database' => [
            'host' => '127.0.0.1',
            'password' => 'Str0ng\'Db#Pass2027!',
        ],
        'smtp' => [
            'password' => '123',
        ],
        'logger' => [
            'level' => 'WARNING',
        ],
        'useCache' => true,
        'restrictedMode' => true,
        'authTokenLifetime' => 8,
        'authTokenMaxIdleTime' => 2,
        'useWebSocket' => true,
        'webSocketUrl' => 'wss://crm.example.com/ws',
    ];
    """
    r_ok = audit_espocrm_config(hardened)
    assert r_ok["findings"] == [], f"Expected 0 findings, got {r_ok['findings']}"
    assert r_ok["score"] == 100
    print(f"PASS P05 self_test | insecure_findings={len(r_bad['findings'])} | hardened_score={r_ok['score']}")


def main():
    ap = argparse.ArgumentParser(description="EspoCRM config.php security auditor")
    ap.add_argument("config_file", nargs="?", help="Path to EspoCRM config.php")
    ap.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.config_file:
        ap.error("Provide config_file or --self-test")
    res = audit_espocrm_config(Path(args.config_file).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0)


if __name__ == "__main__":
    main()
