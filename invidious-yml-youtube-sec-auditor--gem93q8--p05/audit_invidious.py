#!/usr/bin/env python3
"""Invidious config.yml Security Auditor (P05 / gem93q8).

Offline static security auditor for self-hosted Invidious instances (`config.yml`).
Zero mandatory third-party dependencies (uses PyYAML if available, else built-in parser).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_SECRETS = {
    "", "change_me", "changeme", "secret", "password", "invidious", "kemal",
    "postgres", "example", "your_hmac_key", "replace_me", "123456", "admin",
    "test", "default", "my_secret_key",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def _strip_inline_comment(val: str) -> str:
    in_s = False
    in_d = False
    escaped = False
    for idx, ch in enumerate(val):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_d:
            escaped = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            if idx == 0 or val[idx - 1].isspace():
                return val[:idx].strip()
    return val.strip()


def _parse_scalar(raw: str) -> Any:
    s = _strip_inline_comment(raw)
    if not s or s in ("~", "null", "Null", "NULL"):
        return None
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(x.strip()) for x in inner.split(",")]
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if re.fullmatch(r"-?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?", s):
        return float(s)
    return s


def parse_yaml_config(text: str) -> tuple[dict[str, Any], list[str], str | None]:
    """Parse YAML config and detect duplicate top-level/nested keys."""
    dup_keys: list[str] = []
    seen_stack: list[tuple[int, set[str], str]] = [(-1, set(), "")]
    block_indent: int | None = None
    multiline_quote: str | None = None
    for line in text.splitlines():
        stripped = line.strip()
        indent = len(line) - len(line.lstrip(" "))
        if block_indent is not None:
            if not stripped or indent > block_indent:
                continue
            block_indent = None
        if multiline_quote is not None:
            esc = False
            for ch in line:
                if esc:
                    esc = False
                    continue
                if ch == "\\" and multiline_quote == '"':
                    esc = True
                    continue
                if ch == multiline_quote:
                    multiline_quote = None
                    break
            continue
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- "):
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+)\s*:(.*)$", stripped)
        if m:
            k = m.group(1)
            while len(seen_stack) > 1 and indent <= seen_stack[-1][0]:
                seen_stack.pop()
            parent_prefix = seen_stack[-1][2]
            full_k = f"{parent_prefix}.{k}" if parent_prefix else k
            if k in seen_stack[-1][1]:
                dup_keys.append(full_k)
            else:
                seen_stack[-1][1].add(k)
            rhs = _strip_inline_comment(m.group(2))
            if not rhs:
                seen_stack.append((indent, set(), full_k))
            elif re.match(r"^[|>][+-]?\d*$", rhs):
                block_indent = indent
            elif rhs[0] in ("'", '"') and not (len(rhs) >= 2 and rhs.endswith(rhs[0]) and not rhs.endswith("\\" + rhs[0])):
                multiline_quote = rhs[0]

    if yaml is not None:
        try:
            data = yaml.safe_load(text)
            if data is None:
                return {}, dup_keys, None
            if not isinstance(data, dict):
                return {}, dup_keys, "YAML root must be a mapping (key: value)."
            return data, dup_keys, None
        except Exception as exc:
            return {}, dup_keys, f"YAML parse error: {exc}"

    # Fallback lightweight YAML subset parser
    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    last_list_target: tuple[int, dict[str, Any], str] | None = None
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()
        if stripped.startswith("- "):
            if last_list_target and indent >= last_list_target[0]:
                _, target_dict, target_key = last_list_target
                if not isinstance(target_dict.get(target_key), list):
                    target_dict[target_key] = []
                target_dict[target_key].append(_parse_scalar(stripped[2:]))
                continue
            return {}, dup_keys, f"Unexpected list item at line {lineno}"
        if ":" not in stripped:
            return {}, dup_keys, f"Invalid YAML line {lineno}: missing ':'"
        k, v = stripped.split(":", 1)
        k = k.strip()
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        curr = stack[-1][1]
        v_clean = _strip_inline_comment(v)
        if v_clean == "":
            sub: dict[str, Any] = {}
            curr[k] = sub
            stack.append((indent, sub))
            last_list_target = (indent, curr, k)
        else:
            curr[k] = _parse_scalar(v)
            last_list_target = None
    return root, dup_keys, None


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq = {ch: s.count(ch) for ch in set(s)}
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def audit_config(text: str) -> dict[str, Any]:
    cfg, dup_keys, parse_err = parse_yaml_config(text)
    findings: list[Finding] = []
    if parse_err:
        findings.append(Finding(
            "INV-00", "CRITICAL", "<parser>",
            f"Malformed config.yml: {parse_err}",
            "Fix YAML syntax before deploying Invidious."
        ))
        return _summarize(findings)

    if dup_keys:
        findings.append(Finding(
            "INV-DUP", "MEDIUM", ",".join(sorted(set(dup_keys))),
            f"Duplicate YAML keys detected ({', '.join(sorted(set(dup_keys)))}); later entries silently override earlier ones.",
            "Remove duplicate keys from config.yml."
        ))

    # INV-01: hmac_key strength
    hmac_key = str(cfg.get("hmac_key") or "").strip()
    if not hmac_key or hmac_key.lower() in WEAK_SECRETS or len(hmac_key) < 32 or _shannon_entropy(hmac_key) < 3.0:
        findings.append(Finding(
            "INV-01", "CRITICAL", "hmac_key",
            "hmac_key is missing, default/placeholder, shorter than 32 chars, or low-entropy (enables session/token forgery).",
            "Generate a random 32+ char secret via `openssl rand -hex 32` and set `hmac_key`."
        ))

    # INV-02: db.password or database_url credentials
    raw_db = cfg.get("db")
    if raw_db is not None and not isinstance(raw_db, dict):
        findings.append(Finding(
            "INV-00", "HIGH", "db",
            f"Config key 'db' must be a YAML mapping, got {type(raw_db).__name__}.",
            "Define `db:` as a mapping with host/port/user/password/dbname."
        ))
    db = raw_db if isinstance(raw_db, dict) else {}
    db_pass = str(db.get("password") or "").strip()
    db_url = str(cfg.get("database_url") or "").strip()
    if db_url:
        try:
            parsed_db = urlparse(db_url)
            url_pass = parsed_db.password or ""
            if not url_pass or url_pass.lower() in WEAK_SECRETS or len(url_pass) < 12:
                findings.append(Finding(
                    "INV-02", "CRITICAL", "database_url",
                    "database_url contains a missing, default, or short (<12 chars) PostgreSQL password.",
                    "Use a strong unique PostgreSQL password (>=16 random chars) in database_url."
                ))
        except ValueError:
            findings.append(Finding(
                "INV-02", "HIGH", "database_url",
                "database_url could not be parsed cleanly as a valid URI.",
                "Verify database_url syntax: postgres://user:pass@host:5432/invidious."
            ))
    elif not db_pass or db_pass.lower() in WEAK_SECRETS or len(db_pass) < 12:
        findings.append(Finding(
            "INV-02", "CRITICAL", "db.password",
            "PostgreSQL db.password is missing, default (e.g. 'kemal'), or shorter than 12 characters.",
            "Set a strong random db.password (>=16 chars) and update the PostgreSQL role."
        ))

    # INV-03: host_binding
    host_binding = str(cfg.get("host_binding") or "0.0.0.0").strip()
    https_only = bool(cfg.get("https_only", False))
    if host_binding in ("0.0.0.0", "::", "*"):
        findings.append(Finding(
            "INV-03", "HIGH", "host_binding",
            f"host_binding is '{host_binding}', exposing Invidious HTTP port directly on all network interfaces.",
            "Bind to '127.0.0.1' (or internal container network) behind a TLS-terminating reverse proxy."
        ))

    # INV-04: https_only
    if not https_only:
        findings.append(Finding(
            "INV-04", "HIGH", "https_only",
            "https_only is false/unset; cookies and links are not enforced over HTTPS.",
            "Set `https_only: true` and serve Invidious exclusively behind HTTPS."
        ))

    # INV-05: open registration without captcha
    reg_enabled = bool(cfg.get("registration_enabled", True))
    captcha_enabled = bool(cfg.get("captcha_enabled", True))
    if reg_enabled and not captcha_enabled:
        findings.append(Finding(
            "INV-05", "HIGH", "registration_enabled/captcha_enabled",
            "registration_enabled is true while captcha_enabled is false, exposing the instance to automated account spam.",
            "Set `captcha_enabled: true` or disable public registration (`registration_enabled: false`)."
        ))

    # INV-06: login_enabled over non-HTTPS
    login_enabled = bool(cfg.get("login_enabled", True))
    if login_enabled and not https_only:
        findings.append(Finding(
            "INV-06", "HIGH", "login_enabled",
            "login_enabled is true while https_only is false, risking cleartext credential interception.",
            "Enable `https_only: true` whenever user login is enabled."
        ))

    # INV-07: admins list check
    admins = cfg.get("admins")
    if isinstance(admins, list):
        bad_admins = [str(a) for a in admins if str(a).lower() in ("admin", "root", "test", "user")]
        if bad_admins:
            findings.append(Finding(
                "INV-07", "MEDIUM", "admins",
                f"admins list includes generic predictable username(s): {', '.join(bad_admins)}.",
                "Use non-generic administrator account names."
            ))

    # INV-08: check_tables in production
    if bool(cfg.get("check_tables", False)):
        findings.append(Finding(
            "INV-08", "MEDIUM", "check_tables",
            "check_tables is true; official Invidious docs recommend setting it to false after initial DB setup.",
            "Set `check_tables: false` once database tables are initialized."
        ))

    # INV-09: domain / external_port consistency
    domain = str(cfg.get("domain") or "").strip()
    ext_port = cfg.get("external_port")
    if https_only and (not domain or domain.lower() in ("localhost", "127.0.0.1")):
        findings.append(Finding(
            "INV-09", "MEDIUM", "domain",
            "https_only is true but domain is unset or set to localhost.",
            "Set `domain` to your public FQDN (e.g. invidious.example.com) and `external_port: 443`."
        ))
    elif ext_port == 80 and https_only:
        findings.append(Finding(
            "INV-09", "MEDIUM", "external_port",
            "external_port is 80 while https_only is true (protocol/port mismatch).",
            "Set `external_port: 443` for standard HTTPS deployments."
        ))

    # INV-10: pubsub feeds without domain
    if bool(cfg.get("use_pubsub_feeds", False)) and not domain:
        findings.append(Finding(
            "INV-10", "MEDIUM", "use_pubsub_feeds",
            "use_pubsub_feeds is enabled without a configured public domain.",
            "Configure `domain` and a strong `hmac_key` before enabling PubSubHubbub webhooks."
        ))

    # INV-11: public statistics exposure
    if bool(cfg.get("statistics_enabled", False)):
        findings.append(Finding(
            "INV-11", "LOW", "statistics_enabled",
            "statistics_enabled is true, exposing user counts and instance metadata at /api/v1/stats.",
            "Set `statistics_enabled: false` if you operate a private instance."
        ))

    # INV-12: banner XSS risk
    banner = str(cfg.get("banner") or "")
    if re.search(r"<\s*script|on\w+\s*=|javascript:", banner, re.IGNORECASE):
        findings.append(Finding(
            "INV-12", "HIGH", "banner",
            "banner contains potentially unsafe script/event-handler markup (XSS risk).",
            "Remove inline scripts and event handlers from `banner`."
        ))

    return _summarize(findings)


def _summarize(findings: list[Finding]) -> dict[str, Any]:
    penalty = sum(SEVERITY_PENALTY.get(f.severity, 5) for f in findings)
    score = max(0, 100 - penalty)
    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 60 else "D" if score >= 40 else "F"
    counts = {lvl: sum(1 for f in findings if f.severity == lvl) for lvl in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    return {
        "score": score,
        "grade": grade,
        "counts": counts,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> int:
    insecure_yml = """
db:
  user: kemal
  password: kemal
  host: 127.0.0.1
  port: 5432
  dbname: invidious
check_tables: true
hmac_key: CHANGE_ME
host_binding: 0.0.0.0
https_only: false
registration_enabled: true
captcha_enabled: false
login_enabled: true
admins: [admin]
statistics_enabled: true
banner: "<script>alert(1)</script>"
"""
    r_bad = audit_config(insecure_yml)
    bad_ids = {f["rule_id"] for f in r_bad["findings"]}
    expected_bad = {"INV-01", "INV-02", "INV-03", "INV-04", "INV-05", "INV-06", "INV-07", "INV-08", "INV-11", "INV-12"}
    assert expected_bad.issubset(bad_ids), f"Missing expected findings: {expected_bad - bad_ids}"
    assert r_bad["score"] == 0 and r_bad["grade"] == "F"

    hardened_yml = """
db:
  user: invidious_app
  password: "V9!xK2#mQ7@pL4$zR8^nT1"
  host: 127.0.0.1
  port: 5432
  dbname: invidious
check_tables: false
hmac_key: "8f3c1e9a4b7d206f5c8e1a3b9d4f7021a6c3e8b5d2f9041c7a3e6b8d1f4c9a2e"
host_binding: 127.0.0.1
domain: invidious.example.org
external_port: 443
https_only: true
registration_enabled: false
captcha_enabled: true
login_enabled: true
admins: [ops_curator]
statistics_enabled: false
"""
    r_good = audit_config(hardened_yml)
    assert r_good["score"] == 100 and r_good["grade"] == "A", f"Hardened config had findings: {r_good['findings']}"

    # Duplicate key & database_url weak password test
    dup_yml = """
database_url: postgres://user:123456@localhost:5432/invidious
hmac_key: "8f3c1e9a4b7d206f5c8e1a3b9d4f7021a6c3e8b5d2f9041c7a3e6b8d1f4c9a2e"
hmac_key: "short"
host_binding: 127.0.0.1
https_only: true
domain: invidious.example.org
"""
    r_dup = audit_config(dup_yml)
    dup_ids = {f["rule_id"] for f in r_dup["findings"]}
    assert "INV-DUP" in dup_ids and "INV-01" in dup_ids and "INV-02" in dup_ids

    # Malformed YAML
    r_mal = audit_config("db: [unclosed")
    assert any(f["rule_id"] == "INV-00" for f in r_mal["findings"])

    print(f"SELF-TEST PASS: insecure_score={r_bad['score']} ({len(r_bad['findings'])} findings), hardened_score={r_good['score']}, dup_detected=True, malformed_caught=True")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Invidious config.yml Security Auditor")
    ap.add_argument("config", nargs="?", help="Path to Invidious config.yml")
    ap.add_argument("--json", action="store_true", help="Output report as JSON")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if any CRITICAL or HIGH finding exists")
    ap.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.config:
        ap.error("Provide a config.yml path or use --self-test")

    text = Path(args.config).read_text(encoding="utf-8")
    report = audit_config(text)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Invidious Security Audit | Score: {report['score']}/100 (Grade {report['grade']})")
        print(f"Counts: {report['counts']}")
        for f in report["findings"]:
            print(f"  [{f['severity']}] {f['rule_id']} ({f['key']}): {f['message']}")
            print(f"      Fix: {f['remediation']}")
    if args.strict and (report["counts"]["CRITICAL"] > 0 or report["counts"]["HIGH"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
