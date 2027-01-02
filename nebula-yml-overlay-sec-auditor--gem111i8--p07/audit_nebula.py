#!/usr/bin/env python3
"""Nebula Overlay Mesh config.yml Security Auditor (P07 / gem111i8).

Audits Slack/Defined Networking Nebula overlay `config.yml` files for:
- Overly permissive inbound firewall rules (`port: any` + `host: any`)
- Exposed Nebula SSH admin daemon (`sshd.enabled: true` on `0.0.0.0` or missing `authorized_users`)
- Missing certificate revocation blocklist (`pki.blocklist`)
- Missing `pki.disconnect_invalid: true`
- Risky default/internet routes in `tun.unsafe_routes` (`0.0.0.0/0`, `::/0`)
- Unrestricted Lighthouse DNS listener (`lighthouse.serve_dns` on `0.0.0.0`)
- Non-standard/weak cipher selection (must be `aes` or `chachapoly`)
- Verbose `logging.level: debug` in production
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


VALID_CIPHERS = {"aes", "chachapoly"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str


def _as_dict(val: Any) -> Dict[str, Any]:
    return val if isinstance(val, dict) else {}


def _as_list(val: Any) -> List[Any]:
    return val if isinstance(val, list) else []


def audit_nebula_yaml(text: str) -> Dict[str, object]:
    findings: List[Finding] = []
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        findings.append(
            Finding(
                rule_id="NEB000",
                severity="CRITICAL",
                path="(root)",
                message=f"Invalid YAML syntax: {exc}",
                remediation="Fix YAML syntax errors before deploying Nebula config.",
            )
        )
        return {
            "auditor": "nebula-yml-overlay-sec-auditor",
            "security_score": 0,
            "severity_counts": {"CRITICAL": 1, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
            "passed": False,
            "findings": [asdict(f) for f in findings],
        }

    if not isinstance(doc, dict):
        findings.append(
            Finding(
                rule_id="NEB000",
                severity="CRITICAL",
                path="(root)",
                message="Nebula config root must be a YAML mapping.",
                remediation="Provide a valid Nebula YAML object.",
            )
        )
        return {
            "auditor": "nebula-yml-overlay-sec-auditor",
            "security_score": 0,
            "severity_counts": {"CRITICAL": 1, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
            "passed": False,
            "findings": [asdict(f) for f in findings],
        }

    # NEB001: Inbound firewall any-port + any-host
    fw = _as_dict(doc.get("firewall"))
    inbound = _as_list(fw.get("inbound"))
    for idx, rule in enumerate(inbound):
        if not isinstance(rule, dict):
            continue
        port = str(rule.get("port", "")).strip().lower()
        host = str(rule.get("host", "")).strip().lower()
        proto = str(rule.get("proto", "any")).strip().lower()
        groups = rule.get("groups")
        has_group_restriction = isinstance(groups, list) and len(groups) > 0 and "any" not in [str(g).lower() for g in groups]
        if port in {"any", "0-65535", "1-65535"} and (host == "any" or (not host and not has_group_restriction)):
            findings.append(
                Finding(
                    rule_id="NEB001",
                    severity="CRITICAL",
                    path=f"firewall.inbound[{idx}]",
                    message=f"Inbound rule allows port='any' (proto='{proto}') from any host/group on the overlay.",
                    remediation="Restrict inbound rules to explicit ports and Nebula certificate groups.",
                )
            )

    # NEB002: sshd admin listener exposure
    sshd = _as_dict(doc.get("sshd"))
    if sshd.get("enabled") is True:
        listen = str(sshd.get("listen", "")).strip()
        auth_users = _as_list(sshd.get("authorized_users"))
        if listen.startswith(("0.0.0.0:", ":::", "[::]:", ":")):
            findings.append(
                Finding(
                    rule_id="NEB002",
                    severity="HIGH",
                    path="sshd.listen",
                    message=f"Nebula debug SSHD is bound to wildcard interface '{listen}'.",
                    remediation="Bind sshd.listen to '127.0.0.1:2222' or disable sshd in production.",
                )
            )
        if not auth_users:
            findings.append(
                Finding(
                    rule_id="NEB002",
                    severity="HIGH",
                    path="sshd.authorized_users",
                    message="sshd.enabled is true but sshd.authorized_users is empty.",
                    remediation="Define explicit authorized_users with SSH public keys or disable sshd.",
                )
            )

    # NEB003 & NEB007: PKI revocation blocklist & disconnect_invalid
    pki = _as_dict(doc.get("pki"))
    if "blocklist" not in pki or not isinstance(pki.get("blocklist"), list):
        findings.append(
            Finding(
                rule_id="NEB003",
                severity="MEDIUM",
                path="pki.blocklist",
                message="pki.blocklist is not configured; revoked host certificates cannot be blocked.",
                remediation="Define pki.blocklist (even as an explicitly managed list) via automation.",
            )
        )
    if pki.get("disconnect_invalid") is not True:
        findings.append(
            Finding(
                rule_id="NEB007",
                severity="HIGH",
                path="pki.disconnect_invalid",
                message="pki.disconnect_invalid is not set to true; expired/blocklisted peers stay connected.",
                remediation="Set pki.disconnect_invalid: true so revoked or expired peers are dropped immediately.",
            )
        )

    # NEB004: tun.unsafe_routes default/broad routes
    tun = _as_dict(doc.get("tun"))
    unsafe_routes = _as_list(tun.get("unsafe_routes"))
    for idx, r in enumerate(unsafe_routes):
        if not isinstance(r, dict):
            continue
        route = str(r.get("route", "")).strip()
        if route in {"0.0.0.0/0", "::/0"}:
            findings.append(
                Finding(
                    rule_id="NEB004",
                    severity="HIGH",
                    path=f"tun.unsafe_routes[{idx}].route",
                    message=f"Default internet route '{route}' configured in tun.unsafe_routes.",
                    remediation="Scope unsafe_routes to narrow internal CIDR subnets instead of full default routes.",
                )
            )

    # NEB005: Lighthouse serve_dns exposed on wildcard
    lh = _as_dict(doc.get("lighthouse"))
    if lh.get("serve_dns") is True:
        dns_cfg = _as_dict(lh.get("dns"))
        dns_host = str(dns_cfg.get("host", "0.0.0.0")).strip()
        if dns_host in {"0.0.0.0", "::", ""}:
            findings.append(
                Finding(
                    rule_id="NEB005",
                    severity="HIGH",
                    path="lighthouse.dns.host",
                    message=f"Lighthouse DNS server is enabled and listening on '{dns_host or '0.0.0.0'}'.",
                    remediation="Bind lighthouse.dns.host to the node's Nebula overlay IP or 127.0.0.1.",
                )
            )

    # NEB006: Cipher check
    if "cipher" in doc:
        cipher = str(doc.get("cipher", "")).strip().lower()
        if cipher not in VALID_CIPHERS:
            findings.append(
                Finding(
                    rule_id="NEB006",
                    severity="HIGH",
                    path="cipher",
                    message=f"Unsupported or non-standard cipher '{cipher}'.",
                    remediation="Set cipher to 'aes' (AES-256-GCM) or 'chachapoly'.",
                )
            )

    # NEB008: Logging level debug
    logging_cfg = _as_dict(doc.get("logging"))
    if str(logging_cfg.get("level", "info")).strip().lower() == "debug":
        findings.append(
            Finding(
                rule_id="NEB008",
                severity="LOW",
                path="logging.level",
                message="logging.level is set to 'debug', which may log sensitive handshake metadata and impact throughput.",
                remediation="Set logging.level: info in production.",
            )
        )

    sev_rank = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    findings.sort(key=lambda f: (sev_rank.get(f.severity, 9), f.rule_id, f.path))
    counts = {s: sum(1 for f in findings if f.severity == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - counts["CRITICAL"] * 30 - counts["HIGH"] * 18 - counts["MEDIUM"] * 10 - counts["LOW"] * 4)
    return {
        "auditor": "nebula-yml-overlay-sec-auditor",
        "security_score": score,
        "severity_counts": counts,
        "passed": counts["CRITICAL"] == 0 and counts["HIGH"] == 0,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> None:
    secure_yml = """
pki:
  ca: /etc/nebula/ca.crt
  cert: /etc/nebula/host.crt
  key: /etc/nebula/host.key
  blocklist: []
  disconnect_invalid: true
cipher: chachapoly
lighthouse:
  am_lighthouse: true
  serve_dns: true
  dns:
    host: 192.168.100.1
    port: 53
sshd:
  enabled: false
tun:
  dev: nebula1
  unsafe_routes:
    - route: 10.20.0.0/24
      via: 192.168.100.2
logging:
  level: info
firewall:
  outbound:
    - port: any
      proto: any
      host: any
  inbound:
    - port: 443
      proto: tcp
      groups:
        - web-clients
"""
    r_ok = audit_nebula_yaml(secure_yml)
    assert r_ok["passed"] is True and r_ok["security_score"] == 100 and not r_ok["findings"], r_ok

    bad_yml = """
pki:
  ca: /etc/nebula/ca.crt
  disconnect_invalid: false
cipher: rc4
lighthouse:
  am_lighthouse: true
  serve_dns: true
  dns:
    host: 0.0.0.0
    port: 53
sshd:
  enabled: true
  listen: 0.0.0.0:2222
  authorized_users: []
tun:
  unsafe_routes:
    - route: 0.0.0.0/0
      via: 192.168.100.2
logging:
  level: debug
firewall:
  inbound:
    - port: any
      proto: any
      host: any
"""
    r_bad = audit_nebula_yaml(bad_yml)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    for expected in ("NEB001", "NEB002", "NEB003", "NEB004", "NEB005", "NEB006", "NEB007", "NEB008"):
        assert expected in ids, f"Missing {expected} in {ids}"
    assert r_bad["passed"] is False

    r_syn = audit_nebula_yaml("pki: [unterminated")
    assert r_syn["passed"] is False and r_syn["findings"][0]["rule_id"] == "NEB000"

    print(
        json.dumps(
            {
                "self_test": "PASS",
                "secure_score": r_ok["security_score"],
                "insecure_findings": len(r_bad["findings"]),
                "syntax_error_handled": True,
            },
            indent=2,
        )
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Nebula config.yml for overlay security misconfigurations.")
    parser.add_argument("config_file", nargs="?", help="Path to Nebula config.yml")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any finding")
    parser.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args(argv)

    if args.self_test:
        run_self_test()
        return 0
    if not args.config_file:
        parser.error("Provide a config.yml path or --self-test.")

    text = Path(args.config_file).read_text(encoding="utf-8")
    report = audit_nebula_yaml(text)
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Nebula Security Score: {report['security_score']}/100 ({len(report['findings'])} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} {f['path']}: {f['message']}")
    if args.strict and report["findings"]:
        return 2
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
