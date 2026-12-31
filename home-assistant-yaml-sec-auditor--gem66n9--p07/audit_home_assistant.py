#!/usr/bin/env python3
"""Home Assistant configuration.yaml Security Auditor (gem66n9-p07).

Offline static security auditor for Home Assistant `configuration.yaml`.
Uses PyYAML SafeLoader (with custom constructors for !secret / !include tags)
to audit HTTP trusted_proxies wildcards, missing ip_ban_enabled, CORS wildcards,
trusted_networks auth bypasses, hardcoded credentials (instead of !secret),
and insecure MQTT/recorder configurations.
"""
from __future__ import annotations

import argparse
import json
import ipaddress
import re
import sys
from urllib.parse import urlparse
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List

import yaml


@dataclass
class Finding:
    rule_id: str
    severity: str
    section: str
    message: str
    remediation: str


class HomeAssistantSafeLoader(yaml.SafeLoader):
    pass


def _secret_ctor(loader: yaml.Loader, node: yaml.Node) -> str:
    return f"__HA_SECRET__:{loader.construct_scalar(node)}"


def _include_ctor(loader: yaml.Loader, node: yaml.Node) -> str:
    return f"__HA_INCLUDE__:{loader.construct_scalar(node)}"


for tag in ("!secret",):
    HomeAssistantSafeLoader.add_constructor(tag, _secret_ctor)
for tag in ("!include", "!include_dir_list", "!include_dir_named", "!include_dir_merge_list", "!include_dir_merge_named", "!env_var"):
    HomeAssistantSafeLoader.add_constructor(tag, _include_ctor)


SENSITIVE_KEY_RE = re.compile(r"(password|api_key|access_token|secret|client_secret|token)", re.IGNORECASE)
SAFE_METADATA_SUFFIXES = ("_header", "_name", "_url", "_file", "_path", "_type", "_env")


def _is_wildcard_net(entry: Any) -> bool:
    s = str(entry).strip()
    if s == "*":
        return True
    try:
        return ipaddress.ip_network(s, strict=False).prefixlen == 0
    except ValueError:
        return False


def find_hardcoded_secrets(obj: Any, path: str = "") -> List[tuple[str, str]]:
    hits: List[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{path}.{k}" if path else str(k)
            ks = str(k).lower()
            if isinstance(v, str) and SENSITIVE_KEY_RE.search(ks) and not ks.endswith(SAFE_METADATA_SUFFIXES):
                if not v.startswith("__HA_SECRET__:") and not v.startswith("__HA_INCLUDE__:") and v.strip():
                    hits.append((sub, str(k)))
            else:
                hits.extend(find_hardcoded_secrets(v, sub))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(find_hardcoded_secrets(item, f"{path}[{idx}]"))
    return hits


def audit_ha_config(cfg: Dict[str, Any]) -> List[Finding]:
    findings: List[Finding] = []
    if not isinstance(cfg, dict):
        return findings

    http = cfg.get("http")
    if "http" in cfg and isinstance(http, dict):
        # HA-001: Wildcard trusted_proxies
        if http.get("use_x_forwarded_for"):
            proxies = http.get("trusted_proxies") or []
            if isinstance(proxies, str):
                proxies = [proxies]
            if any(_is_wildcard_net(p) for p in proxies):
                findings.append(Finding(
                    rule_id="HA-001",
                    severity="CRITICAL",
                    section="http.trusted_proxies",
                    message="trusted_proxies contains wildcard CIDR (0.0.0.0/0 or ::/0), allowing X-Forwarded-For IP spoofing.",
                    remediation="Restrict trusted_proxies to the exact reverse proxy IP/CIDR.",
                ))

        # HA-002: Missing IP ban protection
        if http.get("ip_ban_enabled") is False or (http.get("ip_ban_enabled") is None):
            findings.append(Finding(
                rule_id="HA-002",
                severity="MEDIUM",
                section="http.ip_ban_enabled",
                message="http.ip_ban_enabled is not set to true; brute-force login attempts are not auto-banned.",
                remediation="Set `ip_ban_enabled: true` and `login_attempts_threshold: 5` under `http:`.",
            ))

        # HA-003: Wildcard CORS
        cors = http.get("cors_allowed_origins") or []
        if isinstance(cors, str):
            cors = [cors]
        if any(str(c).strip() == "*" for c in cors):
            findings.append(Finding(
                rule_id="HA-003",
                severity="HIGH",
                section="http.cors_allowed_origins",
                message="cors_allowed_origins includes wildcard '*', allowing cross-origin access to Home Assistant APIs.",
                remediation="List only explicit trusted origin URLs in cors_allowed_origins.",
            ))

        # HA-004: SSL disabled when listening on 0.0.0.0 without reverse proxy
        host = str(http.get("server_host", "")).strip()
        if host == "0.0.0.0" and not http.get("ssl_certificate") and not http.get("use_x_forwarded_for"):
            findings.append(Finding(
                rule_id="HA-004",
                severity="HIGH",
                section="http.server_host",
                message="Home Assistant binds directly to 0.0.0.0 without SSL certificate or reverse proxy.",
                remediation="Enable TLS (`ssl_certificate` + `ssl_key`) or bind to 127.0.0.1 behind an HTTPS proxy.",
            ))

    # HA-005: trusted_networks auth_provider with allow_bypass_login or broad CIDR
    ha_core = cfg.get("homeassistant") or {}
    if isinstance(ha_core, dict):
        providers = ha_core.get("auth_providers") or []
        if isinstance(providers, list):
            for idx, prov in enumerate(providers):
                if isinstance(prov, dict) and prov.get("type") == "trusted_networks":
                    nets = prov.get("trusted_networks") or []
                    if isinstance(nets, str):
                        nets = [nets]
                    if any(_is_wildcard_net(n) for n in nets):
                        findings.append(Finding(
                            rule_id="HA-005",
                            severity="CRITICAL",
                            section=f"homeassistant.auth_providers[{idx}]",
                            message="trusted_networks auth provider trusts 0.0.0.0/0 or ::/0, bypassing authentication for all hosts.",
                            remediation="Restrict trusted_networks to specific local device IPs or remove the provider.",
                        ))
                    elif prov.get("allow_bypass_login") is True:
                        findings.append(Finding(
                            rule_id="HA-005B",
                            severity="HIGH",
                            section=f"homeassistant.auth_providers[{idx}]",
                            message="trusted_networks has allow_bypass_login: true, enabling zero-click login from trusted subnets.",
                            remediation="Set allow_bypass_login: false or narrow trusted_networks to dedicated kiosk IPs.",
                        ))

    # HA-006: Hardcoded credentials instead of !secret
    hardcoded = find_hardcoded_secrets(cfg)
    if hardcoded:
        paths = ", ".join(p for p, _ in hardcoded[:5])
        findings.append(Finding(
            rule_id="HA-006",
            severity="HIGH",
            section="secrets",
            message=f"Found {len(hardcoded)} hardcoded credential(s) in configuration.yaml instead of !secret ({paths}).",
            remediation="Move all passwords, API keys, and tokens to secrets.yaml and reference them with `!secret <key>`.",
        ))

    # HA-007: Recorder db_url with inline plaintext password
    recorder = cfg.get("recorder") or {}
    if isinstance(recorder, dict):
        db_url = str(recorder.get("db_url", ""))
        if db_url and not db_url.startswith(("__HA_SECRET__:", "__HA_INCLUDE__:")):
            try:
                has_pw = bool(urlparse(db_url).password)
            except ValueError:
                has_pw = False
        else:
            has_pw = False
        if has_pw:
            findings.append(Finding(
                rule_id="HA-007",
                severity="HIGH",
                section="recorder.db_url",
                message="recorder.db_url embeds database credentials directly in configuration.yaml.",
                remediation="Store recorder.db_url in secrets.yaml and reference it as `db_url: !secret recorder_db_url`.",
            ))

    return findings


def load_ha_yaml(text: str) -> Dict[str, Any]:
    data = yaml.load(text, Loader=HomeAssistantSafeLoader)
    return data if isinstance(data, dict) else {}


def run_self_tests() -> None:
    vuln_yaml = """
homeassistant:
  name: Home
  auth_providers:
    - type: trusted_networks
      trusted_networks:
        - 0.0.0.0/0
      allow_bypass_login: true
http:
  use_x_forwarded_for: true
  trusted_proxies:
    - 0.0.0.0/0
  ip_ban_enabled: false
  cors_allowed_origins:
    - "*"
mqtt:
  broker: 192.168.1.10
  password: my-plaintext-mqtt-password
recorder:
  db_url: postgresql://ha:supersecret@192.168.1.20/homeassistant
"""
    res = audit_ha_config(load_ha_yaml(vuln_yaml))
    ids = {f.rule_id for f in res}
    expected = {"HA-001", "HA-002", "HA-003", "HA-005", "HA-006", "HA-007"}
    assert expected.issubset(ids), f"Missing rules: {expected - ids}"

    hardened_yaml = """
homeassistant:
  name: Home
  auth_providers:
    - type: homeassistant
http:
  use_x_forwarded_for: true
  trusted_proxies:
    - 172.30.33.0/24
  ip_ban_enabled: true
  login_attempts_threshold: 5
  cors_allowed_origins:
    - https://ha.example.com
mqtt:
  broker: 192.168.1.10
  password: !secret mqtt_password
recorder:
  db_url: !secret recorder_db_url
"""
    clean = audit_ha_config(load_ha_yaml(hardened_yaml))
    assert len(clean) == 0, f"Expected 0 findings on hardened config, got {clean}"
    print(f"SELF_TEST_PASS: vuln_findings={len(res)}, hardened_findings={len(clean)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Home Assistant configuration.yaml Security Auditor")
    parser.add_argument("yaml_file", nargs="?", help="Path to configuration.yaml")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in self-tests")
    args = parser.parse_args()

    if args.self_test:
        run_self_tests()
        return 0
    if not args.yaml_file:
        parser.error("Provide a configuration.yaml path or --self-test")

    text = Path(args.yaml_file).read_text(encoding="utf-8")
    findings = audit_ha_config(load_ha_yaml(text))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.section}): {f.message}")
            print(f"  Fix: {f.remediation}")
        print(f"Total findings: {len(findings)}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
