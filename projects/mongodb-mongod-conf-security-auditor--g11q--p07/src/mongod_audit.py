"""Offline MongoDB mongod.conf Security & TLS Auditor CLI (V2)."""
import argparse
import json
import sys
from pathlib import Path
import yaml


def _as_bool(val, default=False):
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in ("true", "yes", "1", "on"):
        return True
    if s in ("false", "no", "0", "off"):
        return False
    return default


def audit_mongod_text(text):
    findings = []
    try:
        cfg = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        return [{"rule": "MNG000", "severity": "HIGH", "message": f"Invalid YAML syntax: {exc}"}]
    if not isinstance(cfg, dict):
        return [{"rule": "MNG000", "severity": "HIGH", "message": "Empty or non-mapping mongod.conf"}]

    sec = cfg.get("security") or {}
    net = cfg.get("net") or {}
    repl = cfg.get("replication") or {}

    # MNG001: security.authorization must be enabled
    auth = str(sec.get("authorization", "disabled")).lower()
    if auth != "enabled":
        findings.append({
            "rule": "MNG001",
            "severity": "CRITICAL",
            "message": f"security.authorization is '{auth}'; set to 'enabled' to enforce RBAC.",
        })

    # MNG002: exposed bindIpAll / 0.0.0.0 / :: (strip IPv6 brackets)
    bind_all = _as_bool(net.get("bindIpAll"), default=False)
    bind_ip = str(net.get("bindIp", "127.0.0.1"))
    ips = [p.strip().strip("[]") for p in bind_ip.split(",")]
    exposed = bind_all or any(ip in ("0.0.0.0", "::", "*") for ip in ips)

    using_legacy_ssl = "tls" not in net and isinstance(net.get("ssl"), dict)
    tls = net.get("tls") or net.get("ssl") or {}
    tls_mode = str(tls.get("mode", "disabled")).lower()
    strict_tls = tls_mode in ("requiretls", "requiressl")

    if exposed and not strict_tls:
        findings.append({
            "rule": "MNG002",
            "severity": "CRITICAL",
            "message": f"MongoDB binds public interface (bindIp='{bind_ip}', bindIpAll={bind_all}) without net.tls.mode: requireTLS.",
        })
    elif not strict_tls:
        findings.append({
            "rule": "MNG003",
            "severity": "HIGH",
            "message": f"net.tls.mode is '{tls_mode or 'unset'}'; require 'requireTLS' (preferTLS/allowTLS allow downgrade).",
        })

    if using_legacy_ssl and tls_mode == "requiressl":
        findings.append({
            "rule": "MNG009",
            "severity": "LOW",
            "message": "Legacy net.ssl.mode: requireSSL is deprecated; migrate to net.tls.mode: requireTLS.",
        })

    # MNG004: allowInvalidCertificates / allowInvalidHostnames
    if _as_bool(tls.get("allowInvalidCertificates")) or _as_bool(tls.get("allowInvalidHostnames")):
        findings.append({
            "rule": "MNG004",
            "severity": "HIGH",
            "message": "TLS certificate or hostname validation is bypassed (allowInvalidCertificates/allowInvalidHostnames: true).",
        })

    # MNG008: disabledProtocols must disable TLS1_0 and TLS1_1 when TLS is configured
    if strict_tls or tls_mode in ("prefertls", "preferssl", "allowtls", "allowssl"):
        disabled_raw = str(tls.get("disabledProtocols", ""))
        disabled_set = {p.strip().upper() for p in disabled_raw.split(",") if p.strip()}
        if not {"TLS1_0", "TLS1_1"}.issubset(disabled_set):
            findings.append({
                "rule": "MNG008",
                "severity": "HIGH",
                "message": "net.tls.disabledProtocols should explicitly disable 'TLS1_0,TLS1_1'.",
            })

    # MNG005: javascriptEnabled
    if _as_bool(sec.get("javascriptEnabled"), default=True) is not False:
        findings.append({
            "rule": "MNG005",
            "severity": "MEDIUM",
            "message": "security.javascriptEnabled is not explicitly false; disable server-side JS ($where/mapReduce) unless required.",
        })

    # MNG006: replication without keyFile / x509 clusterAuthMode
    if repl.get("replSetName"):
        has_cluster_auth = bool(sec.get("keyFile")) or str(sec.get("clusterAuthMode", "")).lower() == "x509"
        if not has_cluster_auth:
            findings.append({
                "rule": "MNG006",
                "severity": "HIGH",
                "message": "Replica set configured without security.keyFile or clusterAuthMode: x509.",
            })

    # MNG007: missing auditLog
    if not cfg.get("auditLog"):
        findings.append({
            "rule": "MNG007",
            "severity": "LOW",
            "message": "auditLog section is not configured for security event auditing.",
        })

    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description="MongoDB mongod.conf Security Auditor")
    parser.add_argument("file", help="Path to mongod.conf")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    findings = audit_mongod_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
