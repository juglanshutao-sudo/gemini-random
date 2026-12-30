#!/usr/bin/env python3
"""Harbor Container Registry (harbor.yml) TLS, Secrets & Scanner Security Auditor."""
import argparse, json, re, sys
from dataclasses import asdict, dataclass
from typing import List
from urllib.parse import urlparse
import yaml

ENV_REF_RE = re.compile(r"^\$\{[A-Z0-9_]+\}$")
WEAK_PASSWORDS = {"harbor12345", "root123", "admin", "password", "changeme", "123456"}

@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str

def audit_harbor(yaml_text: str) -> List[Finding]:
    data = yaml.safe_load(yaml_text)
    if not isinstance(data, dict):
        return []
    findings: List[Finding] = []

    # HARBOR-001: Missing https section or cert/key
    https_cfg = data.get("https")
    if not isinstance(https_cfg, dict) or not https_cfg.get("certificate") or not https_cfg.get("private_key"):
        findings.append(Finding("HARBOR-001", "CRITICAL", "https", "Harbor HTTPS TLS certificate/private_key is not configured.", "Configure https.port, https.certificate, and https.private_key."))

    # HARBOR-002: Missing, empty, default, or hardcoded harbor_admin_password
    apw = str(data.get("harbor_admin_password") or "").strip()
    if not apw:
        findings.append(Finding("HARBOR-002", "CRITICAL", "harbor_admin_password", "harbor_admin_password is empty or missing.", "Set a strong >=16-char password via ${ENV_VAR} secret injection."))
    elif not ENV_REF_RE.match(apw):
        sev = "CRITICAL" if apw.lower() in WEAK_PASSWORDS or len(apw) < 12 else "HIGH"
        findings.append(Finding("HARBOR-002", sev, "harbor_admin_password", "Hardcoded or weak default harbor_admin_password in harbor.yml.", "Rotate password to >=16 chars and inject via ${ENV_VAR} secret manager."))

    # HARBOR-003: Missing, empty, or hardcoded database.password
    db = data.get("database") or {}
    if isinstance(db, dict):
        dpw = str(db.get("password") or "").strip()
        if not dpw:
            findings.append(Finding("HARBOR-003", "HIGH", "database.password", "PostgreSQL database.password is empty or missing.", "Inject database.password via ${ENV_VAR} external secret reference."))
        elif not ENV_REF_RE.match(dpw):
            findings.append(Finding("HARBOR-003", "HIGH", "database.password", "Hardcoded plaintext PostgreSQL database.password in harbor.yml.", "Inject database.password via ${ENV_VAR} external secret reference."))

    # HARBOR-004: Cleartext external_url (http://)
    ext_url = str(data.get("external_url") or "").strip()
    if ext_url.lower().startswith("http://"):
        host = (urlparse(ext_url).hostname or "").lower()
        if host not in ("127.0.0.1", "localhost", "::1"):
            findings.append(Finding("HARBOR-004", "HIGH", "external_url", f"external_url uses cleartext HTTP ('{ext_url}').", "Switch external_url to https://."))

    # HARBOR-005 / HARBOR-006: Trivy scanner weakened (ignore_unfixed / skip_update / insecure)
    trivy = data.get("trivy") or {}
    if isinstance(trivy, dict):
        if trivy.get("skip_update") is True:
            findings.append(Finding("HARBOR-005", "MEDIUM", "trivy.skip_update", "Trivy vulnerability DB updates are disabled (skip_update: true).", "Set trivy.skip_update: false or configure air-gapped DB sync."))
        if trivy.get("ignore_unfixed") is True:
            findings.append(Finding("HARBOR-005", "MEDIUM", "trivy.ignore_unfixed", "Trivy suppresses unfixed CVEs (ignore_unfixed: true).", "Set trivy.ignore_unfixed: false for complete vulnerability visibility."))
        if trivy.get("insecure") is True:
            findings.append(Finding("HARBOR-006", "HIGH", "trivy.insecure", "Trivy TLS verification is disabled (trivy.insecure: true).", "Set trivy.insecure: false and mount internal CA."))

    # HARBOR-007: internal_tls disabled
    itls = data.get("internal_tls") or {}
    if not isinstance(itls, dict) or itls.get("enabled") is not True:
        findings.append(Finding("HARBOR-007", "MEDIUM", "internal_tls.enabled", "Harbor internal component TLS (internal_tls.enabled) is not enabled.", "Set internal_tls.enabled: true with dedicated internal CA."))

    return findings

def run_self_test() -> int:
    hardened = """
hostname: registry.corp.example
external_url: https://registry.corp.example
https:
  port: 443
  certificate: /etc/harbor/tls/fullchain.pem
  private_key: /etc/harbor/tls/privkey.pem
internal_tls:
  enabled: true
harbor_admin_password: ${HARBOR_ADMIN_PW}
database:
  password: ${HARBOR_DB_PW}
trivy:
  skip_update: false
  ignore_unfixed: false
  insecure: false
"""
    vuln = """
hostname: registry.corp.example
external_url: http://registry.corp.example
harbor_admin_password: $HARBOR12345
database:
  password: ""
trivy:
  skip_update: true
  ignore_unfixed: true
  insecure: true
internal_tls:
  enabled: false
"""
    f1 = audit_harbor(hardened)
    assert len(f1) == 0, f"Hardened failed: {f1}"
    f2 = audit_harbor(vuln)
    ids = {f.rule_id for f in f2}
    assert {"HARBOR-001", "HARBOR-002", "HARBOR-003", "HARBOR-004", "HARBOR-005", "HARBOR-006", "HARBOR-007"}.issubset(ids), f"Missing: {ids}"
    print("SELF-TEST PASSED: 2/2 Harbor harbor.yml security audit suites verified (incl. empty password, $HARBOR12345, ignore_unfixed).")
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
    res = audit_harbor(text)
    if args.json:
        print(json.dumps([asdict(x) for x in res], indent=2, ensure_ascii=False))
    else:
        for f in res:
            print(f"[{f.severity}] {f.rule_id} ({f.path}): {f.message}")
    sys.exit(1 if any(f.severity in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
