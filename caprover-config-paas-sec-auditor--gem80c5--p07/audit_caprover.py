#!/usr/bin/env python3
"""
P07: CapRover Self-Hosted PaaS (config-override.json / captain-config.json) Security Auditor
Batch: 20270101-gem-80c5 (gem80c5)
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}
WEAK_PASSWORDS = {"", "captain42", "changeme", "password", "admin", "caprover", "123456"}


def audit_config(cfg: dict) -> list:
    if not isinstance(cfg, dict):
        raise ValueError("CapRover config root must be a JSON object")
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    if cfg.get("hasRootSsl") is False:
        add("CAP-NO-ROOT-SSL", "CRITICAL", "hasRootSsl=false leaves the CapRover control plane without TLS.",
            "Enable HTTPS on the root domain via Let's Encrypt in CapRover settings.")

    if cfg.get("forceSsl") is False:
        add("CAP-NO-FORCE-SSL", "HIGH", "forceSsl=false permits plaintext HTTP access to the CapRover dashboard/API.",
            "Enable forceSsl=true to redirect all HTTP control-plane traffic to HTTPS.")

    pw = str(cfg.get("defaultPassword") or cfg.get("captainPassword") or "").strip()
    if pw and (pw.lower() in WEAK_PASSWORDS or len(pw) < 12):
        add("CAP-WEAK-PASSWORD", "CRITICAL", "Default or weak CapRover admin password (e.g., captain42) detected.",
            "Immediately rotate the CapRover admin password to a >= 16-char random secret and remove from override config.")

    salt = str(cfg.get("captainSalt", "") or "").strip()
    if "captainSalt" in cfg and (salt.lower() in WEAK_PASSWORDS or len(salt) < 24):
        add("CAP-WEAK-SALT", "HIGH", f"captainSalt is weak or < 24 chars (len={len(salt)}).",
            "Use a >= 32-char CSPRNG captainSalt.")

    if str(cfg.get("skipVerifyingDomains", "")).lower() in {"true", "1"} or cfg.get("skipVerifyingDomains") is True:
        add("CAP-SKIP-DOMAIN-VERIFY", "MEDIUM", "skipVerifyingDomains=true bypasses DNS ownership checks before issuing certs/routing.",
            "Set skipVerifyingDomains=false in production.")

    reg = str(cfg.get("dockerRegistry", "") or "").strip()
    if reg:
        try:
            u = urlparse(reg if "://" in reg else "http://" + reg)
            if not reg.lower().startswith("https://") and (u.hostname or "").lower() not in LOOPBACK:
                add("CAP-HTTP-REGISTRY", "HIGH", f"dockerRegistry uses plaintext HTTP ('{reg}').",
                    "Use HTTPS for remote Docker registries to protect image pull credentials and layers.")
        except ValueError:
            add("CAP-HTTP-REGISTRY", "MEDIUM", f"Malformed dockerRegistry '{reg}'.", "Provide a valid HTTPS registry URL.")

    if cfg.get("isDebug") is True or str(cfg.get("nodeEnv", "production")).lower() == "development":
        add("CAP-DEBUG-ENABLED", "LOW", "Debug/development mode enabled in CapRover configuration.",
            "Disable isDebug and run with nodeEnv='production'.")

    return findings


def self_test() -> int:
    insecure = {
        "hasRootSsl": False,
        "forceSsl": False,
        "defaultPassword": "captain42",
        "captainSalt": "short_salt",
        "skipVerifyingDomains": True,
        "dockerRegistry": "http://registry.remote.example.com:5000",
        "isDebug": True,
    }
    hardened = {
        "hasRootSsl": True,
        "forceSsl": True,
        "captainSalt": "9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b",
        "skipVerifyingDomains": False,
        "dockerRegistry": "https://registry.remote.example.com",
        "isDebug": False,
        "nodeEnv": "production",
    }
    f_bad = audit_config(insecure)
    f_good = audit_config(hardened)
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"CAPROVER SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="CapRover PaaS JSON Config Security Auditor")
    ap.add_argument("config", nargs="?", help="Path to config-override.json or captain-config.json")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.config:
        ap.error("Provide JSON config path or --self-test")
    try:
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
        findings = audit_config(cfg)
    except Exception as exc:
        print(f"ERROR: failed to parse {args.config}: {exc}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['id']}: {f['message']}")
    sys.exit(1 if any(f["severity"] in {"CRITICAL", "HIGH"} for f in findings) else 0)


if __name__ == "__main__":
    main()
