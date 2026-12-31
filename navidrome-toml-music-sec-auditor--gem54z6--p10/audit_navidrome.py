#!/usr/bin/env python3
"""Navidrome Self-Hosted Music Server navidrome.toml Security Auditor (v1.0).

Audits Navidrome TOML configurations for ReverseProxyUserHeader spoofing
without ReverseProxyWhitelist, wildcard proxy whitelists, exposed Prometheus
metrics, EnableTranscodingConfig command-injection surface, non-HTTPS BaseUrl,
and missing PasswordEncryptionKey.
"""
from __future__ import annotations

import argparse
import json
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    message: str
    remediation: str


def _is_loopback(addr: str) -> bool:
    return (addr or "").strip().lower().strip("[]") in {"127.0.0.1", "localhost", "::1"}


def audit_config(cfg: Dict[str, Any]) -> List[Finding]:
    findings: List[Finding] = []

    # 1. ReverseProxyUserHeader auth bypass risk
    rp_hdr = str(cfg.get("ReverseProxyUserHeader", "")).strip()
    rp_wl = str(cfg.get("ReverseProxyWhitelist", "")).strip()
    if rp_hdr:
        if not rp_wl or "0.0.0.0/0" in rp_wl or "::/0" in rp_wl or "*" in rp_wl:
            findings.append(Finding(
                "ND-PROXY-BYPASS", "CRITICAL", "ReverseProxyWhitelist",
                f"ReverseProxyUserHeader='{rp_hdr}' is active without a strict ReverseProxyWhitelist (got '{rp_wl or 'empty'}'), allowing header-spoofed admin login.",
                "Restrict ReverseProxyWhitelist to exact trusted proxy IPs/CIDRs (e.g., 127.0.0.1/32).",
            ))

    # 2. EnableTranscodingConfig (allows admin UI to set arbitrary shell commands)
    if cfg.get("EnableTranscodingConfig") is True:
        findings.append(Finding(
            "ND-TRANSCODE-EXEC", "HIGH", "EnableTranscodingConfig",
            "EnableTranscodingConfig=true allows modifying transcoding shell commands from the Web UI.",
            "Set EnableTranscodingConfig = false in production.",
        ))

    # 3. BaseUrl HTTPS
    base_url = str(cfg.get("BaseUrl", "")).strip()
    if base_url and "://" in base_url:
        p = urlparse(base_url)
        if p.scheme != "https" and not _is_loopback(p.hostname or ""):
            findings.append(Finding(
                "ND-HTTP-BASEURL", "HIGH", "BaseUrl",
                f"Non-HTTPS BaseUrl configured: {base_url}.",
                "Use https:// for public Navidrome deployments.",
            ))

    # 4. PasswordEncryptionKey
    pek = str(cfg.get("PasswordEncryptionKey", "")).strip()
    if not pek or len(pek) < 24 or len(set(pek)) < 8:
        findings.append(Finding(
            "ND-WEAK-PEK", "HIGH", "PasswordEncryptionKey",
            "PasswordEncryptionKey is unset or weaker than 24 high-entropy characters.",
            "Generate a 32+ char random PasswordEncryptionKey to protect Subsonic legacy credentials.",
        ))

    # 5. Prometheus metrics on non-loopback
    prom = cfg.get("Prometheus") or {}
    addr = str(cfg.get("Address", "0.0.0.0")).strip()
    if isinstance(prom, dict) and prom.get("Enabled") is True and not _is_loopback(addr):
        findings.append(Finding(
            "ND-PROM-EXPOSED", "MEDIUM", "Prometheus.Enabled",
            f"Prometheus metrics enabled while server Address='{addr}' is non-loopback.",
            "Bind Address = '127.0.0.1' or block Prometheus.MetricsPath at the reverse proxy.",
        ))

    # 6. EnableSharing without review
    if cfg.get("EnableSharing") is True and str(cfg.get("DefaultShareExpiration", "")).strip() in {"", "0", "0h", "0m", "0s", "0m0s"}:
        findings.append(Finding(
            "ND-SHARE-NO-EXPIRY", "MEDIUM", "DefaultShareExpiration",
            "EnableSharing=true without a bounded DefaultShareExpiration.",
            "Set DefaultShareExpiration (e.g., '168h') or disable EnableSharing.",
        ))

    return findings


def run_self_test() -> None:
    bad = """
Address = "0.0.0.0"
BaseUrl = "http://music.corp.example"
ReverseProxyUserHeader = "Remote-User"
ReverseProxyWhitelist = "0.0.0.0/0"
EnableTranscodingConfig = true
EnableSharing = true
PasswordEncryptionKey = "short"

[Prometheus]
Enabled = true
"""
    f_bad = audit_config(tomllib.loads(bad))
    ids = {f.rule_id for f in f_bad}
    for req in ("ND-PROXY-BYPASS", "ND-TRANSCODE-EXEC", "ND-HTTP-BASEURL",
                "ND-WEAK-PEK", "ND-PROM-EXPOSED", "ND-SHARE-NO-EXPIRY"):
        assert req in ids, f"Missing {req}; got {ids}"

    good = """
Address = "127.0.0.1"
BaseUrl = "https://music.corp.example"
ReverseProxyUserHeader = "Remote-User"
ReverseProxyWhitelist = "127.0.0.1/32"
EnableTranscodingConfig = false
EnableSharing = true
DefaultShareExpiration = "168h"
PasswordEncryptionKey = "A9b8C7d6E5f4G3h2I1j0K9l8M7n6O5p4"

[Prometheus]
Enabled = true
"""
    f_ok = audit_config(tomllib.loads(good))
    assert len(f_ok) == 0, f"Expected 0 findings on hardened config, got {f_ok}"
    print(f"NAVIDROME SELF-TEST PASS: insecure={len(f_bad)}, hardened={len(f_ok)}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Navidrome navidrome.toml security auditor")
    ap.add_argument("config_file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        ap.error("Provide config_file or --self-test")
    findings = audit_config(tomllib.loads(Path(args.config_file).read_text(encoding="utf-8")))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.key}): {f.message} -> {f.remediation}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
