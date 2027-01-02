#!/usr/bin/env python3
"""Diun diun.yml Security Auditor (P06).
Offline static security linter for Diun Docker Image Update Notifier YAML configurations.
"""
import argparse, json, re, sys
from typing import Any, Dict, List

import yaml

ENV_PLACEHOLDER_RE = re.compile(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$")

def _is_env_placeholder(val: Any) -> bool:
    return bool(ENV_PLACEHOLDER_RE.fullmatch(str(val).strip()))

def audit_diun(text: str) -> List[Dict[str, str]]:
    try:
        cfg = yaml.safe_load(text)
    except yaml.YAMLError as e:
        return [{"rule": "DIUN-PARSE", "severity": "CRITICAL", "message": f"Invalid YAML syntax: {e}", "remediation": "Fix YAML syntax errors in diun.yml."}]
    if not isinstance(cfg, dict):
        cfg = {}
    findings: List[Dict[str, str]] = []

    # 1. Providers (Docker / Swarm / Podman)
    providers = cfg.get("providers") or {}
    if isinstance(providers, dict):
        for pname in ("docker", "swarm", "podman"):
            p = providers.get(pname)
            if not isinstance(p, dict):
                continue
            ep = str(p.get("endpoint", "")).strip()
            ep_low = ep.lower()
            tls_verify = p.get("tlsVerify")
            if (ep_low.startswith("tcp://") or ep_low.startswith("http://")) and tls_verify is not True:
                findings.append({
                    "rule": "DIUN-001", "severity": "CRITICAL",
                    "message": f"providers.{pname}.endpoint uses insecure remote endpoint ({ep}) without tlsVerify: true.",
                    "remediation": "Use unix:///var/run/docker.sock (read-only) or enable tlsVerify: true with mTLS."
                })
            if tls_verify is False:
                findings.append({
                    "rule": "DIUN-002", "severity": "HIGH",
                    "message": f"providers.{pname}.tlsVerify is explicitly false.",
                    "remediation": "Set tlsVerify: true."
                })
            if p.get("watchByDefault") is True and not p.get("defaultLabels"):
                findings.append({
                    "rule": "DIUN-003", "severity": "LOW",
                    "message": f"providers.{pname}.watchByDefault is true without scoping; may leak internal image names to notifiers.",
                    "remediation": "Prefer opt-in diun.enable=true labels per container."
                })

    # 2. regopts (Registry credentials & insecureTLS)
    regopts = cfg.get("regopts") or []
    if isinstance(regopts, list):
        for idx, ro in enumerate(regopts):
            if not isinstance(ro, dict):
                continue
            rname = ro.get("name", f"regopts[{idx}]")
            if ro.get("insecureTLS") is True:
                findings.append({
                    "rule": "DIUN-004", "severity": "HIGH",
                    "message": f"regopts '{rname}' sets insecureTLS: true, disabling registry certificate validation.",
                    "remediation": "Set insecureTLS: false and mount trusted CA certificates."
                })
            if ro.get("password") and not _is_env_placeholder(ro.get("password")):
                findings.append({
                    "rule": "DIUN-005", "severity": "HIGH",
                    "message": f"regopts '{rname}' hardcodes plaintext registry password.",
                    "remediation": "Use passwordFile or strict ${ENV_VAR} injection instead of plaintext password."
                })

    # 3. Notifiers (webhook, mail, slack, discord, telegram, gotify)
    notif = cfg.get("notif") or {}
    if isinstance(notif, dict):
        wh = notif.get("webhook")
        if isinstance(wh, dict):
            ep = str(wh.get("endpoint", "")).strip()
            if ep.lower().startswith("http://"):
                findings.append({
                    "rule": "DIUN-006", "severity": "HIGH",
                    "message": f"notif.webhook.endpoint uses unencrypted http:// ({ep}).",
                    "remediation": "Use https:// for webhook delivery."
                })
            hdrs = wh.get("headers") or {}
            if isinstance(hdrs, dict):
                for hk, hv in hdrs.items():
                    if str(hk).lower() in ("authorization", "x-api-key", "x-auth-token", "cookie", "x-api-token") and hv and not _is_env_placeholder(hv):
                        findings.append({
                            "rule": "DIUN-007", "severity": "HIGH",
                            "message": f"notif.webhook.headers hardcodes sensitive header '{hk}'.",
                            "remediation": "Inject webhook tokens via DIUN_NOTIF_WEBHOOK_HEADERS env or secret file."
                        })
        mail = notif.get("mail")
        if isinstance(mail, dict):
            if mail.get("insecureSkipVerify") is True:
                findings.append({
                    "rule": "DIUN-008", "severity": "HIGH",
                    "message": "notif.mail.insecureSkipVerify is true, disabling SMTP TLS verification.",
                    "remediation": "Set insecureSkipVerify: false."
                })
            if mail.get("ssl") is False:
                findings.append({
                    "rule": "DIUN-009", "severity": "MEDIUM",
                    "message": "notif.mail.ssl is false; SMTP credentials may travel unencrypted.",
                    "remediation": "Enable TLS/SSL on SMTP transport."
                })
            if mail.get("password") and not _is_env_placeholder(mail.get("password")):
                findings.append({
                    "rule": "DIUN-010", "severity": "HIGH",
                    "message": "notif.mail.password is hardcoded in diun.yml.",
                    "remediation": "Use passwordFile or DIUN_NOTIF_MAIL_PASSWORD_FILE."
                })
        for svc, key in (("slack", "webhookURL"), ("discord", "webhookURL"), ("telegram", "token"), ("gotify", "token")):
            block = notif.get(svc)
            if isinstance(block, dict) and block.get(key) and not _is_env_placeholder(block.get(key)):
                findings.append({
                    "rule": "DIUN-011", "severity": "HIGH",
                    "message": f"notif.{svc}.{key} is hardcoded in diun.yml.",
                    "remediation": f"Move notif.{svc}.{key} to a secret file (*File) or environment variable."
                })

    return findings

def self_test() -> None:
    insecure = """
providers:
  docker:
    endpoint: TCP://10.0.0.5:2375
    tlsVerify: false
    watchByDefault: true
regopts:
  - name: private-reg
    username: ci
    password: "${not_valid_placeholder_password"
    insecureTLS: true
notif:
  webhook:
    endpoint: HTTP://hooks.internal/diun
    headers:
      999: numeric-key-should-not-crash
      Authorization: Bearer secret_token_999
      Cookie: session=abc123
  mail:
    host: smtp.example.com
    ssl: false
    insecureSkipVerify: true
    password: smtp-password-plain
  telegram:
    token: 123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
"""
    hardened = """
providers:
  docker:
    endpoint: unix:///var/run/docker.sock
    watchByDefault: false
regopts:
  - name: private-reg
    usernameFile: /run/secrets/reg_user
    password: "${REG_PASSWORD}"
    insecureTLS: false
notif:
  webhook:
    endpoint: https://hooks.example.com/diun
  mail:
    host: smtp.example.com
    ssl: true
    insecureSkipVerify: false
    passwordFile: /run/secrets/smtp_pass
  telegram:
    tokenFile: /run/secrets/tg_token
"""
    bad = audit_diun(insecure)
    good = audit_diun(hardened)
    rules = {f["rule"] for f in bad}
    expected = {f"DIUN-0{i:02d}" for i in range(1, 12)}
    assert expected.issubset(rules), f"Missing rules: {expected - rules}"
    assert len(good) == 0, f"Hardened had findings: {good}"
    bad_yaml = audit_diun("providers: [broken")
    assert any(f["rule"] == "DIUN-PARSE" for f in bad_yaml), "Missing DIUN-PARSE"
    print(f"P06 Diun self-test PASS (insecure={len(bad)} findings, all 11 rules covered, hardened=0)")

def main():
    ap = argparse.ArgumentParser(description="Diun diun.yml Security Auditor")
    ap.add_argument("file", nargs="?", help="Path to diun.yml")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.error("Provide a diun.yml path or --self-test")
    with open(args.file, "r", encoding="utf-8") as f:
        findings = audit_diun(f.read())
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for item in findings:
            print(f"[{item['severity']}] {item['rule']}: {item['message']}")
    sys.exit(1 if findings else 0)

if __name__ == "__main__":
    main()
