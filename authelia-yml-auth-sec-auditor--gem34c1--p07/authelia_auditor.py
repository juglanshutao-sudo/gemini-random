#!/usr/bin/env python3
"""Authelia (configuration.yml) Authentication, Session & Access Control Security Auditor."""
import argparse, json, re, sys
from dataclasses import asdict, dataclass
from typing import List
import yaml

ENV_REF_RE = re.compile(r"^\$\{[A-Z0-9_]+\}$")

@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str

def _check_secret(val, path: str, findings: List[Finding], min_len: int = 32) -> None:
    s = str(val or "").strip()
    if not s:
        findings.append(Finding("AUTH-001", "CRITICAL", path, f"Required secret '{path}' is empty or missing.", "Provide >=64-char random secret via mounted secret file or ${ENV_VAR}."))
    elif not ENV_REF_RE.match(s):
        if len(s) < min_len:
            findings.append(Finding("AUTH-001", "CRITICAL", path, f"Weak or short hardcoded secret (<{min_len} chars) at '{path}'.", "Use >=64-char random secret loaded via Authelia secret file or ${ENV_VAR}."))
        else:
            findings.append(Finding("AUTH-001", "HIGH", path, f"Inline plaintext secret committed at '{path}'.", "Move secret out of configuration.yml into mounted secret files (AUTHELIA_*_FILE)."))

def audit_authelia(yaml_text: str) -> List[Finding]:
    data = yaml.safe_load(yaml_text)
    if not isinstance(data, dict):
        return []
    findings: List[Finding] = []

    # AUTH-001: Missing, empty, weak, or hardcoded secrets
    _check_secret(data.get("jwt_secret"), "jwt_secret", findings)
    sess = data.get("session") or {}
    if isinstance(sess, dict):
        _check_secret(sess.get("secret"), "session.secret", findings)
        for idx, c in enumerate(sess.get("cookies") or []):
            if isinstance(c, dict):
                if str(c.get("same_site") or "").lower() == "none":
                    findings.append(Finding("AUTH-002", "MEDIUM", f"session.cookies[{idx}].same_site", "Session cookie uses same_site: none (CSRF exposure).", "Use same_site: lax or strict."))
        if str(sess.get("same_site") or "").lower() == "none":
            findings.append(Finding("AUTH-002", "MEDIUM", "session.same_site", "Session cookie uses same_site: none (CSRF exposure).", "Use same_site: lax or strict."))

    storage = data.get("storage") or {}
    if isinstance(storage, dict):
        _check_secret(storage.get("encryption_key"), "storage.encryption_key", findings)

    # AUTH-003: access_control.default_policy == bypass
    ac = data.get("access_control") or {}
    if isinstance(ac, dict):
        dp = str(ac.get("default_policy") or "").lower()
        if dp == "bypass":
            findings.append(Finding("AUTH-003", "CRITICAL", "access_control.default_policy", "access_control.default_policy is set to 'bypass' (fails open).", "Set default_policy: deny and explicitly whitelist required routes."))
        elif dp == "one_factor":
            findings.append(Finding("AUTH-003", "MEDIUM", "access_control.default_policy", "access_control.default_policy allows single-factor ('one_factor') globally.", "Prefer default_policy: deny or two_factor for sensitive applications."))

    # AUTH-004: Brute-force regulation disabled (max_retries <= 0 or string "0"/"-1")
    reg = data.get("regulation") or {}
    if isinstance(reg, dict) and "max_retries" in reg:
        try:
            mr = int(str(reg.get("max_retries")).strip())
        except ValueError:
            mr = 0
        if mr <= 0:
            findings.append(Finding("AUTH-004", "HIGH", "regulation.max_retries", f"Brute-force regulation is disabled (max_retries: {reg.get('max_retries')}).", "Set regulation.max_retries to 3–5 with find_time and ban_time."))

    # AUTH-005 / AUTH-006: Notifier SMTP TLS skip_verify / disable_require_tls
    notif = data.get("notifier") or {}
    smtp = notif.get("smtp") if isinstance(notif, dict) else None
    if isinstance(smtp, dict):
        tls = smtp.get("tls") or {}
        if isinstance(tls, dict) and tls.get("skip_verify") is True:
            findings.append(Finding("AUTH-005", "HIGH", "notifier.smtp.tls.skip_verify", "SMTP notifier disables TLS certificate verification (skip_verify: true).", "Set skip_verify: false and configure certificates_directory."))
        if smtp.get("disable_require_tls") is True:
            findings.append(Finding("AUTH-006", "HIGH", "notifier.smtp.disable_require_tls", "SMTP notifier allows cleartext fallback (disable_require_tls: true).", "Set disable_require_tls: false."))

    return findings

def run_self_test() -> int:
    hardened = """
jwt_secret: ${AUTHELIA_JWT_SECRET}
session:
  secret: ${AUTHELIA_SESSION_SECRET}
  cookies:
    - domain: example.com
      same_site: lax
storage:
  encryption_key: ${AUTHELIA_STORAGE_KEY}
access_control:
  default_policy: deny
regulation:
  max_retries: 5
notifier:
  smtp:
    disable_require_tls: false
    tls:
      skip_verify: false
"""
    vuln = """
jwt_secret: $MYSECRET_123
session:
  secret: ""
  cookies:
    - domain: example.com
      same_site: none
storage:
  encryption_key: plain_key_12345678901234567890123456
access_control:
  default_policy: bypass
regulation:
  max_retries: "-1"
notifier:
  smtp:
    disable_require_tls: true
    tls:
      skip_verify: true
"""
    f1 = audit_authelia(hardened)
    assert len(f1) == 0, f"Hardened failed: {f1}"
    f2 = audit_authelia(vuln)
    ids = {f.rule_id for f in f2}
    assert {"AUTH-001", "AUTH-002", "AUTH-003", "AUTH-004", "AUTH-005", "AUTH-006"}.issubset(ids), f"Missing: {ids}"
    print("SELF-TEST PASSED: 2/2 Authelia configuration.yml security audit suites verified (incl. empty secret, $MYSECRET, negative max_retries).")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            text = fh.read()
    else:
        text = sys.stdin.read()
    res = audit_authelia(text)
    if args.json:
        print(json.dumps([asdict(x) for x in res], indent=2, ensure_ascii=False))
    else:
        for f in res:
            print(f"[{f.severity}] {f.rule_id} ({f.path}): {f.message}")
    sys.exit(1 if any(f.severity in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
