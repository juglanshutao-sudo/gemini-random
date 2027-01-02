"""Offline Eclipse Mosquitto mosquitto.conf Security Auditor CLI (V2)."""
import argparse
import json
import re
import sys
from pathlib import Path


def parse_mosquitto_conf(text):
    """Parse mosquitto.conf into global settings and per-listener dicts, stripping inline # comments."""
    global_cfg = {}
    listeners = []
    current = None

    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # Strip inline comments preceded by whitespace
        line = re.split(r"\s+#", line, 1)[0].strip()
        if not line:
            continue
        parts = line.split(None, 1)
        key = parts[0].lower()
        val = parts[1].strip() if len(parts) > 1 else ""
        if key == "listener":
            current = {"listener": val}
            listeners.append(current)
            continue
        target = current if current is not None else global_cfg
        target.setdefault(key, []).append(val)
    return global_cfg, listeners


def _last(cfg, key, default=None):
    vals = cfg.get(key)
    return vals[-1] if vals else default


def audit_mosquitto_text(text):
    findings = []
    gcfg, listeners = parse_mosquitto_conf(text)

    # Synthesize legacy default listener if no explicit listener block exists
    if not listeners:
        legacy_port = _last(gcfg, "port", "1883")
        legacy_bind = _last(gcfg, "bind_address", "127.0.0.1")
        listeners = [{"listener": f"{legacy_port} {legacy_bind}"}]

    global_anon = (_last(gcfg, "allow_anonymous", "false") or "").lower() == "true"
    per_listener = (_last(gcfg, "per_listener_settings", "false") or "").lower() == "true"
    has_global_pw = bool(gcfg.get("password_file") or gcfg.get("plugin") or gcfg.get("auth_plugin"))
    has_global_acl = bool(gcfg.get("acl_file") or gcfg.get("plugin") or gcfg.get("auth_plugin"))
    has_global_mtls = (
        (_last(gcfg, "require_certificate", "false") or "").lower() == "true"
        and bool(gcfg.get("cafile") or gcfg.get("capath"))
    )

    if global_anon and not per_listener:
        findings.append({
            "rule": "MQT001",
            "severity": "CRITICAL",
            "message": "allow_anonymous is true globally; disable anonymous access in production.",
        })

    for lst in listeners:
        spec = lst["listener"].split()
        port = spec[0] if spec else "unknown"
        bind_addr = spec[1] if len(spec) > 1 else "0.0.0.0"

        anon_val = _last(lst, "allow_anonymous")
        if per_listener and anon_val and anon_val.lower() == "true":
            findings.append({
                "rule": "MQT001",
                "severity": "CRITICAL",
                "message": f"Listener {port} ({bind_addr}) enables allow_anonymous true.",
            })

        has_tls = bool(lst.get("certfile") and lst.get("keyfile")) or (
            not per_listener and bool(gcfg.get("certfile") and gcfg.get("keyfile"))
        )
        is_local = bind_addr in ("127.0.0.1", "::1", "localhost")

        if not has_tls and not is_local:
            findings.append({
                "rule": "MQT002",
                "severity": "HIGH",
                "message": f"Listener {port} binds non-loopback ({bind_addr}) without TLS certfile/keyfile.",
            })

        tls_ver = (_last(lst, "tls_version") or _last(gcfg, "tls_version") or "").lower()
        if tls_ver in ("tlsv1", "tlsv1.0", "tlsv1.1"):
            findings.append({
                "rule": "MQT003",
                "severity": "HIGH",
                "message": f"Listener {port} configures deprecated tls_version '{tls_ver}'; require tlsv1.2 or tlsv1.3.",
            })

        has_mtls = (
            (_last(lst, "require_certificate", "false") or "").lower() == "true"
            and bool(lst.get("cafile") or lst.get("capath"))
        ) or (not per_listener and has_global_mtls)

        has_pw = (
            bool(lst.get("password_file") or lst.get("plugin") or lst.get("auth_plugin"))
            or has_mtls
            or (not per_listener and has_global_pw)
        )
        if not has_pw and not is_local:
            findings.append({
                "rule": "MQT004",
                "severity": "HIGH",
                "message": f"Listener {port} ({bind_addr}) has no password_file, auth_plugin, or mTLS configured.",
            })

        has_acl = (
            bool(lst.get("acl_file") or lst.get("plugin") or lst.get("auth_plugin"))
            or (not per_listener and has_global_acl)
        )
        if not has_acl and not is_local:
            findings.append({
                "rule": "MQT005",
                "severity": "MEDIUM",
                "message": f"Listener {port} has no acl_file or auth_plugin for topic-level authorization.",
            })

        max_conn = _last(lst, "max_connections") or _last(gcfg, "max_connections")
        if max_conn is None or max_conn == "-1":
            findings.append({
                "rule": "MQT006",
                "severity": "LOW",
                "message": f"Listener {port} has unlimited max_connections (-1/unset), exposing broker to connection exhaustion.",
            })
        elif (_last(lst, "protocol") or "").lower() == "websockets":
            findings.append({
                "rule": "MQT008",
                "severity": "MEDIUM",
                "message": f"Listener {port} uses protocol websockets with max_connections={max_conn}; Mosquitto websockets listeners may bypass max_connections—enforce limits at a reverse proxy.",
            })

    if _last(gcfg, "max_queued_messages") == "0" or _last(gcfg, "max_queued_bytes") == "0":
        findings.append({
            "rule": "MQT007",
            "severity": "MEDIUM",
            "message": "max_queued_messages or max_queued_bytes is 0 (unlimited), risking OOM under slow QoS 1/2 subscribers.",
        })

    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="Eclipse Mosquitto Security Auditor")
    parser.add_argument("file", help="Path to mosquitto.conf")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    findings = audit_mosquitto_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
