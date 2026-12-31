#!/usr/bin/env python3
"""
P10: Element Web Matrix Client (config.json) Security Auditor
Batch: 20270101-gem-80c5 (gem80c5)
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def _is_insecure_http(url: str) -> bool:
    if not url or not isinstance(url, str):
        return False
    try:
        u = urlparse(url.strip())
        return u.scheme == "http" and (u.hostname or "").lower() not in LOOPBACK
    except ValueError:
        return True


def audit_config(cfg: dict) -> list:
    if not isinstance(cfg, dict):
        raise ValueError("Element Web config.json root must be a JSON object")
    findings = []

    def add(rid, sev, msg, fix):
        findings.append({"id": rid, "severity": sev, "message": msg, "remediation": fix})

    dsc = cfg.get("default_server_config") if isinstance(cfg.get("default_server_config"), dict) else {}
    hs = dsc.get("m.homeserver") if isinstance(dsc.get("m.homeserver"), dict) else {}
    isrv = dsc.get("m.identity_server") if isinstance(dsc.get("m.identity_server"), dict) else {}

    hs_url = str(hs.get("base_url") or cfg.get("hs_url") or "").strip()
    if _is_insecure_http(hs_url):
        add("ELW-HTTP-HOMESERVER", "CRITICAL", f"m.homeserver.base_url uses plaintext HTTP ('{hs_url}').",
            "Use HTTPS for m.homeserver.base_url.")

    is_url = str(isrv.get("base_url") or cfg.get("is_url") or "").strip()
    if _is_insecure_http(is_url):
        add("ELW-HTTP-IDENTITY-SERVER", "HIGH", f"m.identity_server.base_url uses plaintext HTTP ('{is_url}').",
            "Use HTTPS or remove m.identity_server if not needed.")

    if cfg.get("disable_guests") is not True:
        add("ELW-GUESTS-ENABLED", "HIGH", "disable_guests is not true, allowing anonymous guest sessions.",
            "Set disable_guests: true on private Element Web deployments.")

    if cfg.get("disable_custom_urls") is not True:
        add("ELW-CUSTOM-URLS-ALLOWED", "MEDIUM", "disable_custom_urls is not true, allowing users to point the client to arbitrary untrusted homeservers.",
            "Set disable_custom_urls: true on organization-managed deployments.")

    for key in ("integrations_ui_url", "integrations_rest_url"):
        if _is_insecure_http(str(cfg.get(key, "") or "")):
            add("ELW-HTTP-INTEGRATIONS", "HIGH", f"{key} uses plaintext HTTP ('{cfg.get(key)}').",
                f"Serve {key} over HTTPS or disable integrations.")

    if cfg.get("show_labs_settings") is True or cfg.get("showLabsSettings") is True:
        add("ELW-LABS-EXPOSED", "LOW", "show_labs_settings=true exposes unstable experimental crypto/UI toggles to end users.",
            "Set show_labs_settings: false in production.")

    bug_url = str(cfg.get("bug_report_endpoint_url", "") or "").strip()
    if _is_insecure_http(bug_url):
        add("ELW-HTTP-BUGRPT", "HIGH", f"bug_report_endpoint_url uses plaintext HTTP ('{bug_url}'), risking rageshake log interception.",
            "Use HTTPS for bug_report_endpoint_url or remove it.")

    return findings


def self_test() -> int:
    insecure = {
        "default_server_config": {
            "m.homeserver": {"base_url": "http://matrix.example.com", "server_name": "example.com"},
            "m.identity_server": {"base_url": "http://id.example.com"},
        },
        "disable_guests": False,
        "disable_custom_urls": False,
        "integrations_ui_url": "http://scalar.example.com",
        "show_labs_settings": True,
        "bug_report_endpoint_url": "http://rageshake.example.com/submit",
    }
    hardened = {
        "default_server_config": {
            "m.homeserver": {"base_url": "https://matrix.example.com", "server_name": "example.com"},
        },
        "disable_guests": True,
        "disable_custom_urls": True,
        "integrations_ui_url": "https://scalar.example.com",
        "integrations_rest_url": "https://scalar.example.com/api",
        "show_labs_settings": False,
        "bug_report_endpoint_url": "https://rageshake.example.com/submit",
    }
    f_bad = audit_config(insecure)
    f_good = audit_config(hardened)
    assert len(f_bad) == 7, f"Expected 7, got {len(f_bad)}: {[x['id'] for x in f_bad]}"
    assert len(f_good) == 0, f"Expected 0, got {len(f_good)}: {[x['id'] for x in f_good]}"
    print(f"ELEMENT WEB SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_good)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Element Web config.json Security Auditor")
    ap.add_argument("config", nargs="?", help="Path to Element Web config.json")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if not args.config:
        ap.error("Provide config.json path or --self-test")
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
