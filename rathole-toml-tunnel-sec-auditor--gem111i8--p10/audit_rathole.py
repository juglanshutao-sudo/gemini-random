#!/usr/bin/env python3
"""Rathole Reverse-Proxy Tunnel TOML Security Auditor (P10 / gem111i8).

Audits Rathole `server.toml` / `client.toml` configurations using Python stdlib `tomllib`:
- Missing, short (<16 chars), or weak `default_token` / service `token`
- Plaintext `transport.type = "tcp"` on non-loopback `bind_addr` / `remote_addr`
- Noise transport missing `local_private_key` (server) or `remote_public_key` (client)
- TLS transport missing `pkcs12` / `trusted_root`
- Disabled liveness timeouts (`heartbeat_timeout = 0` or `heartbeat_interval = 0`)
- Sensitive service ports (SSH/DB/Redis/Mongo) bound to public wildcard `0.0.0.0` or `::`
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


WEAK_TOKENS = {
    "",
    "changeme",
    "secret",
    "password",
    "token",
    "default_token_if_not_specify",
    "use_a_secret_that_only_you_know",
    "123456",
    "12345678",
    "test",
    "admin",
}

SENSITIVE_PORTS = {22, 2375, 3306, 5432, 6379, 9200, 27017}


@dataclass
class Finding:
    rule_id: str
    severity: str
    path: str
    message: str
    remediation: str


def _parse_host_port(addr: str) -> Tuple[str, Optional[int]]:
    s = addr.strip()
    if s.startswith("["):
        end = s.find("]")
        if end != -1:
            host = s[1:end]
            rest = s[end + 1 :]
            port = int(rest[1:]) if rest.startswith(":") and rest[1:].isdigit() else None
            return host.lower(), port
    if ":" in s:
        h, p = s.rsplit(":", 1)
        return h.lower(), int(p) if p.isdigit() else None
    return s.lower(), None


def _is_loopback(host: str) -> bool:
    return host in {"127.0.0.1", "localhost", "::1"}


def _is_wildcard(host: str) -> bool:
    return host in {"0.0.0.0", "::", "*"}


def _check_token(token: Any, path: str, findings: List[Finding]) -> None:
    if not isinstance(token, str) or not token.strip():
        findings.append(
            Finding(
                rule_id="RATH001",
                severity="CRITICAL",
                path=path,
                message="Authentication token is missing or empty.",
                remediation="Set a random token with at least 24 high-entropy characters.",
            )
        )
        return
    val = token.strip()
    if val.lower() in WEAK_TOKENS or len(val) < 16 or len(set(val)) < 6:
        findings.append(
            Finding(
                rule_id="RATH001",
                severity="HIGH",
                path=path,
                message=f"Authentication token at {path} is weak, placeholder, or shorter than 16 characters.",
                remediation="Generate a strong random token (e.g. 'openssl rand -hex 24').",
            )
        )


def _audit_transport(role: str, cfg: Dict[str, Any], addr: str, findings: List[Finding]) -> None:
    host, _ = _parse_host_port(addr)
    transport = cfg.get("transport") if isinstance(cfg.get("transport"), dict) else {}
    t_type = str(transport.get("type", "tcp")).strip().lower()

    if t_type == "tcp" and host and not _is_loopback(host):
        findings.append(
            Finding(
                rule_id="RATH002",
                severity="HIGH",
                path=f"{role}.transport.type",
                message=f"Plaintext 'tcp' transport used on non-loopback endpoint '{addr}'.",
                remediation="Use 'noise' (Noise Protocol) or 'tls' transport for encrypted control/data channels.",
            )
        )
    elif t_type == "noise":
        noise = transport.get("noise") if isinstance(transport.get("noise"), dict) else {}
        if role == "server" and not str(noise.get("local_private_key", "")).strip():
            findings.append(
                Finding(
                    rule_id="RATH003",
                    severity="CRITICAL",
                    path="server.transport.noise.local_private_key",
                    message="Noise transport enabled on server without local_private_key.",
                    remediation="Generate a keypair with 'rathole --genkey' and set local_private_key.",
                )
            )
        if role == "client" and not str(noise.get("remote_public_key", "")).strip():
            findings.append(
                Finding(
                    rule_id="RATH003",
                    severity="CRITICAL",
                    path="client.transport.noise.remote_public_key",
                    message="Noise transport enabled on client without remote_public_key (MITM risk).",
                    remediation="Pin the server's public key in client.transport.noise.remote_public_key.",
                )
            )
    elif t_type == "tls":
        tls = transport.get("tls") if isinstance(transport.get("tls"), dict) else {}
        if role == "server" and not str(tls.get("pkcs12", "")).strip():
            findings.append(
                Finding(
                    rule_id="RATH004",
                    severity="HIGH",
                    path="server.transport.tls.pkcs12",
                    message="TLS transport enabled on server without pkcs12 identity archive.",
                    remediation="Configure server.transport.tls.pkcs12 and pkcs12_password.",
                )
            )
        elif role == "server" and not str(tls.get("pkcs12_password", "")).strip():
            findings.append(
                Finding(
                    rule_id="RATH004",
                    severity="MEDIUM",
                    path="server.transport.tls.pkcs12_password",
                    message="TLS pkcs12 archive configured without pkcs12_password.",
                    remediation="Protect the pkcs12 keystore with a strong pkcs12_password.",
                )
            )
        if role == "client" and not str(tls.get("trusted_root", "")).strip():
            findings.append(
                Finding(
                    rule_id="RATH004",
                    severity="HIGH",
                    path="client.transport.tls.trusted_root",
                    message="TLS transport enabled on client without trusted_root CA certificate.",
                    remediation="Set client.transport.tls.trusted_root to verify the server certificate.",
                )
            )


def audit_rathole_toml(text: str) -> Dict[str, object]:
    findings: List[Finding] = []
    try:
        doc = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        findings.append(
            Finding(
                rule_id="RATH000",
                severity="CRITICAL",
                path="(root)",
                message=f"Invalid TOML syntax: {exc}",
                remediation="Fix TOML syntax errors.",
            )
        )
        return {
            "auditor": "rathole-toml-tunnel-sec-auditor",
            "security_score": 0,
            "severity_counts": {"CRITICAL": 1, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
            "passed": False,
            "findings": [asdict(f) for f in findings],
        }

    has_server = isinstance(doc.get("server"), dict)
    has_client = isinstance(doc.get("client"), dict)
    if not has_server and not has_client:
        findings.append(
            Finding(
                rule_id="RATH007",
                severity="MEDIUM",
                path="(root)",
                message="Neither [server] nor [client] section found in Rathole config.",
                remediation="Provide a valid [server] or [client] Rathole configuration.",
            )
        )

    for role in ("server", "client"):
        cfg = doc.get(role)
        if not isinstance(cfg, dict):
            continue
        addr_key = "bind_addr" if role == "server" else "remote_addr"
        addr = str(cfg.get(addr_key, ""))
        _audit_transport(role, cfg, addr, findings)

        if "heartbeat_timeout" in cfg and isinstance(cfg["heartbeat_timeout"], int) and cfg["heartbeat_timeout"] <= 0:
            findings.append(
                Finding(
                    rule_id="RATH005",
                    severity="MEDIUM",
                    path=f"{role}.heartbeat_timeout",
                    message="heartbeat_timeout is set to 0, disabling stale-connection eviction.",
                    remediation="Set heartbeat_timeout to a positive integer (e.g. 40).",
                )
            )
        if "heartbeat_interval" in cfg and isinstance(cfg["heartbeat_interval"], int) and cfg["heartbeat_interval"] <= 0:
            findings.append(
                Finding(
                    rule_id="RATH005",
                    severity="MEDIUM",
                    path=f"{role}.heartbeat_interval",
                    message="heartbeat_interval is set to 0, disabling keepalive liveness checks.",
                    remediation="Set heartbeat_interval to a positive integer (e.g. 30).",
                )
            )

        default_tok = cfg.get("default_token")
        if default_tok is not None:
            _check_token(default_tok, f"{role}.default_token", findings)

        services = cfg.get("services") if isinstance(cfg.get("services"), dict) else {}
        for svc_name, svc in services.items():
            if not isinstance(svc, dict):
                continue
            if "token" in svc:
                _check_token(svc.get("token"), f"{role}.services.{svc_name}.token", findings)
            elif default_tok is None:
                _check_token(None, f"{role}.services.{svc_name}.token", findings)

            if role == "server" and "bind_addr" in svc:
                shost, sport = _parse_host_port(str(svc["bind_addr"]))
                if _is_wildcard(shost) and sport in SENSITIVE_PORTS:
                    findings.append(
                        Finding(
                            rule_id="RATH006",
                            severity="HIGH",
                            path=f"server.services.{svc_name}.bind_addr",
                            message=f"Sensitive port {sport} exposed publicly on '{svc['bind_addr']}'.",
                            remediation="Bind internal admin/database ports to 127.0.0.1 or a private VPN interface.",
                        )
                    )

    sev_rank = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    findings.sort(key=lambda f: (sev_rank.get(f.severity, 9), f.rule_id, f.path))
    counts = {s: sum(1 for f in findings if f.severity == s) for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    score = max(0, 100 - counts["CRITICAL"] * 30 - counts["HIGH"] * 18 - counts["MEDIUM"] * 10 - counts["LOW"] * 4)
    return {
        "auditor": "rathole-toml-tunnel-sec-auditor",
        "security_score": score,
        "severity_counts": counts,
        "passed": counts["CRITICAL"] == 0 and counts["HIGH"] == 0,
        "findings": [asdict(f) for f in findings],
    }


def run_self_test() -> None:
    secure_toml = """
[server]
bind_addr = "0.0.0.0:2333"
default_token = "9f3b8c2a1e7d4f6a0b9c8d7e6f5a4b3c"
heartbeat_interval = 30

[server.transport]
type = "noise"

[server.transport.noise]
local_private_key = "dGVzdC1wcml2YXRlLWtleS0zMi1ieXRlcy0xMjM0NTY="

[server.services.web]
bind_addr = "0.0.0.0:8443"
"""
    r_ok = audit_rathole_toml(secure_toml)
    assert r_ok["passed"] is True and r_ok["security_score"] == 100 and not r_ok["findings"], r_ok

    bad_toml = """
[server]
bind_addr = "0.0.0.0:2333"
default_token = "use_a_secret_that_only_you_know"
heartbeat_interval = 0

[server.transport]
type = "tcp"

[server.services.pg]
bind_addr = "0.0.0.0:5432"

[client]
remote_addr = "tunnel.example.com:2333"
heartbeat_timeout = 0

[client.transport]
type = "noise"

[client.services.pg]
local_addr = "127.0.0.1:5432"
"""
    r_bad = audit_rathole_toml(bad_toml)
    ids = {f["rule_id"] for f in r_bad["findings"]}
    for expected in ("RATH001", "RATH002", "RATH003", "RATH005", "RATH006"):
        assert expected in ids, f"Missing {expected} in {ids}"
    assert r_bad["passed"] is False

    r_tls = audit_rathole_toml('[client]\nremote_addr="a.com:2333"\n[client.transport]\ntype="tls"\n')
    assert any(f["rule_id"] == "RATH004" for f in r_tls["findings"])

    print(
        json.dumps(
            {
                "self_test": "PASS",
                "secure_score": r_ok["security_score"],
                "insecure_findings": len(r_bad["findings"]),
                "tls_missing_root_flagged": True,
            },
            indent=2,
        )
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Rathole TOML configs for security misconfigurations.")
    parser.add_argument("toml_file", nargs="?", help="Path to server.toml or client.toml")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any finding")
    parser.add_argument("--self-test", action="store_true", help="Run built-in unit tests")
    args = parser.parse_args(argv)

    if args.self_test:
        run_self_test()
        return 0
    if not args.toml_file:
        parser.error("Provide a TOML file path or --self-test.")

    text = Path(args.toml_file).read_text(encoding="utf-8")
    report = audit_rathole_toml(text)
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Rathole Security Score: {report['security_score']}/100 ({len(report['findings'])} findings)")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} {f['path']}: {f['message']}")
    if args.strict and report["findings"]:
        return 2
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
