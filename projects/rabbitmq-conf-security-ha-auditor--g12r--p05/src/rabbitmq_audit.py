"""RabbitMQ rabbitmq.conf Security & HA Auditor (V2 hardened)."""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path


def _strip_hash_comment(line: str) -> str:
    """Strip '#' comments outside quotes (even without preceding whitespace)."""
    out = []
    in_quote: str | None = None
    for i, ch in enumerate(line):
        if in_quote:
            out.append(ch)
            if ch == in_quote and (i == 0 or line[i - 1] != "\\"):
                in_quote = None
        else:
            if ch in ("'", '"'):
                in_quote = ch
                out.append(ch)
            elif ch == "#":
                break
            else:
                out.append(ch)
    return "".join(out).strip()


def parse_rabbitmq_conf(text: str) -> dict[str, str]:
    cfg: dict[str, str] = {}
    for raw in text.splitlines():
        line = _strip_hash_comment(raw)
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip()] = v.strip().strip('"').strip("'")
    return cfg


def audit_rabbitmq_conf(text: str) -> list[dict]:
    cfg = parse_rabbitmq_conf(text)
    findings: list[dict] = []

    def add(rule: str, sev: str, msg: str, key: str = "") -> None:
        findings.append({"rule": rule, "severity": sev, "key": key, "message": msg})

    # RMQ001: loopback_users exposure
    if cfg.get("loopback_users", "").lower() == "none":
        add("RMQ001", "CRITICAL", "loopback_users = none allows remote guest/default account login", "loopback_users")
    for k, v in cfg.items():
        if k.startswith("loopback_users.") and v.lower() == "false":
            user = k.split(".", 1)[1]
            sev = "CRITICAL" if user == "guest" else "HIGH"
            add("RMQ001", sev, f"loopback_users.{user} = false allows remote login for '{user}'", k)

    # RMQ002: Any active plaintext TCP AMQP listener (listeners.tcp.default, listeners.tcp.1, etc.)
    tcp_keys = {k: v for k, v in cfg.items() if k.startswith("listeners.tcp")}
    if tcp_keys:
        active_tcp = [k for k, v in tcp_keys.items() if v.lower() != "none"]
    else:
        active_tcp = ["listeners.tcp.default (implicit 5672)"]
    has_tls = any(k.startswith("listeners.ssl") and v.lower() != "none" for k, v in cfg.items())

    for tk in active_tcp:
        add("RMQ002", "HIGH", f"Plaintext AMQP listener active ({tk}); disable with '= none' and enforce TLS", tk)

    # RMQ003: Weak TLS versions (AMQP & management)
    for k, v in cfg.items():
        if (k.startswith("ssl_options.versions.") or k.startswith("management.ssl.versions.")) and v.lower() in (
            "tlsv1", "tlsv1.0", "tlsv1.1", "sslv3"
        ):
            add("RMQ003", "HIGH", f"Weak TLS protocol enabled: {v}; restrict to tlsv1.2 / tlsv1.3", k)

    # RMQ004 & RMQ005: TLS peer verification + required certificate/key files
    if has_tls:
        verify = cfg.get("ssl_options.verify", "verify_none").lower()
        if verify != "verify_peer":
            add("RMQ004", "MEDIUM", "TLS listener lacks ssl_options.verify = verify_peer", "ssl_options.verify")
        if cfg.get("ssl_options.fail_if_no_peer_cert", "false").lower() != "true":
            add("RMQ005", "MEDIUM", "TLS listener lacks ssl_options.fail_if_no_peer_cert = true", "ssl_options.fail_if_no_peer_cert")
        for req_key in ("ssl_options.certfile", "ssl_options.keyfile"):
            if not cfg.get(req_key, "").strip():
                add("RMQ009", "HIGH", f"TLS listener enabled without required {req_key}", req_key)
        if verify == "verify_peer" and not cfg.get("ssl_options.cacertfile", "").strip():
            add("RMQ009", "HIGH", "verify_peer enabled without ssl_options.cacertfile", "ssl_options.cacertfile")

    # RMQ006: Plaintext Management HTTP active (even if management.ssl.port is also set)
    if "management.tcp.port" in cfg and cfg["management.tcp.port"].lower() != "none":
        add("RMQ006", "HIGH", "Management HTTP listener (management.tcp.port) active without disabling plaintext", "management.tcp.port")

    # RMQ007: Memory watermark sanity (guard NaN / inf)
    wm = cfg.get("vm_memory_high_watermark.relative")
    if wm is not None:
        try:
            wm_val = float(wm)
            if not math.isfinite(wm_val) or wm_val > 0.8 or wm_val <= 0.0:
                add("RMQ007", "MEDIUM", f"Unsafe vm_memory_high_watermark.relative = {wm} (recommended 0.4-0.7)", "vm_memory_high_watermark.relative")
        except ValueError:
            add("RMQ007", "MEDIUM", f"Non-numeric vm_memory_high_watermark.relative = {wm}", "vm_memory_high_watermark.relative")

    # RMQ008: Hardcoded default_pass (skip env/substitution placeholders)
    dp = cfg.get("default_pass", "")
    if dp and not re.match(r"^\$\((?:env|file):.*\)$|^\$\{.*\}$", dp):
        add("RMQ008", "HIGH", "Hardcoded default_pass in rabbitmq.conf; manage credentials via secrets", "default_pass")

    # RMQ010: HA cluster partition handling
    if cfg.get("cluster_partition_handling", "").lower() == "ignore":
        add("RMQ010", "HIGH", "cluster_partition_handling = ignore risks silent split-brain data loss; use pause_minority or autoheal", "cluster_partition_handling")

    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit RabbitMQ rabbitmq.conf for security & HA risks.")
    ap.add_argument("file", help="Path to rabbitmq.conf")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    args = ap.parse_args(argv)
    text = Path(args.file).read_text(encoding="utf-8")
    findings = audit_rabbitmq_conf(text)
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['key']}): {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
