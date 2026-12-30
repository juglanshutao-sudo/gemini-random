"""Offline RabbitMQ rabbitmq.conf (sysctl-style) Security & HA Auditor CLI."""
import argparse
import json
import re
import sys
from pathlib import Path


def parse_rabbitmq_conf(text):
    cfg = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        line = re.split(r"\s+#", line, 1)[0].strip()
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip().lower()] = v.strip()
    return cfg


def audit_rabbitmq_text(text):
    findings = []
    cfg = parse_rabbitmq_conf(text)

    # RMQ001: loopback_users.guest = false or loopback_users = none
    if cfg.get("loopback_users.guest", "").lower() == "false" or cfg.get("loopback_users", "").lower() == "none":
        findings.append({
            "rule": "RMQ001",
            "severity": "CRITICAL",
            "message": "Default 'guest' user is permitted over non-loopback interfaces (loopback_users.guest = false).",
        })

    # RMQ002: plaintext tcp listener exposed without TLS
    has_tls = any(k.startswith("listeners.ssl") for k in cfg)
    tcp_default = cfg.get("listeners.tcp.default", "5672")
    tcp_disabled = tcp_default.lower() == "none"
    if not tcp_disabled and not has_tls:
        findings.append({
            "rule": "RMQ002",
            "severity": "HIGH",
            "message": f"Plaintext AMQP listener ({tcp_default}) enabled without listeners.ssl.* TLS configured.",
        })

    # RMQ003: weak TLS versions
    for k, v in cfg.items():
        if k.startswith("ssl_options.versions") and v.lower() in ("tlsv1", "tlsv1.0", "tlsv1.1"):
            findings.append({
                "rule": "RMQ003",
                "severity": "HIGH",
                "message": f"Deprecated TLS version '{v}' configured in {k}; require tlsv1.2 or tlsv1.3.",
            })

    # RMQ004: TLS peer verification disabled
    if has_tls:
        if cfg.get("ssl_options.verify", "").lower() != "verify_peer":
            findings.append({
                "rule": "RMQ004",
                "severity": "HIGH",
                "message": "ssl_options.verify is not 'verify_peer'; TLS client/server certificate verification is weakened.",
            })
        if cfg.get("ssl_options.fail_if_no_peer_cert", "").lower() != "true":
            findings.append({
                "rule": "RMQ005",
                "severity": "MEDIUM",
                "message": "ssl_options.fail_if_no_peer_cert is not true; clients without certificates may connect.",
            })

    # RMQ006: management UI over plain HTTP
    if "management.tcp.port" in cfg and "management.ssl.port" not in cfg:
        findings.append({
            "rule": "RMQ006",
            "severity": "HIGH",
            "message": "Management HTTP API (management.tcp.port) is enabled without management.ssl.port TLS.",
        })

    # RMQ007: unsafe vm_memory_high_watermark
    wm = cfg.get("vm_memory_high_watermark.relative")
    if wm is not None:
        try:
            wm_val = float(wm)
            if wm_val > 0.8 or wm_val <= 0.0:
                findings.append({
                    "rule": "RMQ007",
                    "severity": "MEDIUM",
                    "message": f"vm_memory_high_watermark.relative={wm_val} is outside safe production range (0.4..0.8).",
                })
        except ValueError:
            findings.append({"rule": "RMQ007", "severity": "MEDIUM", "message": f"Invalid vm_memory_high_watermark.relative='{wm}'."})

    # RMQ008: default_pass hardcoded
    if "default_pass" in cfg:
        findings.append({
            "rule": "RMQ008",
            "severity": "HIGH",
            "message": "Hardcoded default_pass in rabbitmq.conf; provision credentials via definitions or secret manager.",
        })

    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="RabbitMQ rabbitmq.conf Security & HA Auditor")
    parser.add_argument("file")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    findings = audit_rabbitmq_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
