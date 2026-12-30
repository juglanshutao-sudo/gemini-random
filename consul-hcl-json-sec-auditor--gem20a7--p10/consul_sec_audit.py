#!/usr/bin/env python3
"""HashiCorp Consul HCL & JSON Config Security Auditor (Batch 20 P10 — V3 Hardened)."""
import argparse
import json
import re
import sys
from pathlib import Path


def _parse_hcl_scalar(val: str):
    v = val.strip().rstrip(",")
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1]
    low = v.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low == "null":
        return None
    try:
        return int(v)
    except ValueError:
        return v


def parse_consul_config(text: str) -> dict:
    """Parse Consul config in either JSON or lightweight HCL format."""
    stripped = text.strip()
    if not stripped:
        return {}
    if stripped.startswith("{"):
        return json.loads(stripped)

    # Lightweight recursive-descent HCL block/assignment parser
    root = {}
    stack = [root]
    for raw_line in text.splitlines():
        # Strip # and // comments outside quotes
        line = re.sub(r'(?<!:)//.*$', '', raw_line)
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line == "}":
            if len(stack) > 1:
                stack.pop()
            continue
        m_block = re.match(r'^([A-Za-z0-9_.\-]+)(?:\s+"([^"]+)")?\s*\{\s*$', line)
        if m_block:
            key = m_block.group(1)
            sub = {}
            stack[-1][key] = sub
            stack.append(sub)
            continue
        m_kv = re.match(r'^"?([A-Za-z0-9_.\-]+)"?\s*=\s*(.+)$', line)
        if m_kv:
            k, v = m_kv.group(1), m_kv.group(2)
            stack[-1][k] = _parse_hcl_scalar(v)
    return root


def audit_consul(text: str):
    cfg = parse_consul_config(text)
    if not isinstance(cfg, dict):
        cfg = {}
    findings = []

    acl = cfg.get("acl") or {}
    if not isinstance(acl, dict):
        acl = {}
    if not acl.get("enabled", False):
        findings.append({"id": "CSL-001", "severity": "CRITICAL", "msg": "Consul ACL system is not enabled (acl.enabled != true)."})
    if str(acl.get("default_policy", "allow")).lower() != "deny":
        findings.append({"id": "CSL-002", "severity": "CRITICAL", "msg": "acl.default_policy must be 'deny' (zero-trust default)."})

    if not cfg.get("encrypt"):
        findings.append({"id": "CSL-006", "severity": "HIGH", "msg": "Gossip encryption key ('encrypt') is missing; Serf LAN/WAN traffic is plaintext."})

    tls = cfg.get("tls") or {}
    if not isinstance(tls, dict):
        tls = {}
    tls_def = tls.get("defaults") or {}
    if not isinstance(tls_def, dict):
        tls_def = {}

    v_in = cfg.get("verify_incoming") if "verify_incoming" in cfg else tls_def.get("verify_incoming", False)
    v_out = cfg.get("verify_outgoing") if "verify_outgoing" in cfg else tls_def.get("verify_outgoing", False)
    if not (v_in and v_out):
        findings.append({"id": "CSL-003", "severity": "HIGH", "msg": "mTLS verification incomplete: require both verify_incoming and verify_outgoing = true."})

    client_addr = str(cfg.get("client_addr", "127.0.0.1") or "127.0.0.1")
    tokens = [t.strip() for t in client_addr.split() if t.strip()]
    if any(t in ("0.0.0.0", "::", "[::]") for t in tokens):
        findings.append({"id": "CSL-004", "severity": "HIGH", "msg": f"client_addr ('{client_addr}') exposes HTTP/DNS APIs on wildcard interface."})

    if cfg.get("enable_script_checks", False) or cfg.get("enable_local_script_checks", False):
        findings.append({"id": "CSL-005", "severity": "CRITICAL", "msg": "enable_script_checks or enable_local_script_checks is enabled (remote/local RCE risk)."})

    return findings


def self_test():
    bad_json = json.dumps({
        "acl": {"enabled": False, "default_policy": "allow"},
        "tls": None,
        "client_addr": "0.0.0.0 127.0.0.1",
        "enable_local_script_checks": True,
    })
    good_json = json.dumps({
        "encrypt": "pUqJrVyVRj5BSUyptkM/VA==",
        "acl": {"enabled": True, "default_policy": "deny"},
        "tls": {"defaults": {"verify_incoming": True, "verify_outgoing": True}},
        "client_addr": "127.0.0.1",
        "enable_script_checks": False,
    })
    good_hcl = """
    # Hardened Consul HCL config
    encrypt = "pUqJrVyVRj5BSUyptkM/VA=="
    client_addr = "127.0.0.1"
    enable_script_checks = false
    acl {
      enabled = true
      default_policy = "deny"
    }
    tls {
      defaults {
        verify_incoming = true
        verify_outgoing = true
      }
    }
    """
    bad_hcl = """
    client_addr = "0.0.0.0"
    enable_script_checks = true
    acl {
      enabled = false
      default_policy = "allow"
    }
    """
    f_bj = audit_consul(bad_json)
    f_gj = audit_consul(good_json)
    f_gh = audit_consul(good_hcl)
    f_bh = audit_consul(bad_hcl)
    assert len(f_bj) == 6, f"Expected 6 bad JSON findings, got {f_bj}"
    assert len(f_gj) == 0, f"Expected 0 good JSON findings, got {f_gj}"
    assert len(f_gh) == 0, f"Expected 0 good HCL findings, got {f_gh}"
    assert len(f_bh) == 6, f"Expected 6 bad HCL findings, got {f_bh}"
    print(json.dumps({"self_test": "PASS", "bad_json": len(f_bj), "good_json": len(f_gj), "good_hcl": len(f_gh), "bad_hcl": len(f_bh)}))


def main():
    ap = argparse.ArgumentParser(description="Consul HCL/JSON security auditor")
    ap.add_argument("file", nargs="?", help="Path to consul.hcl or consul.json")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.file:
        ap.print_help()
        sys.exit(2)
    findings = audit_consul(Path(args.file).read_text(encoding="utf-8"))
    print(json.dumps({"file": args.file, "findings": findings}, indent=2, ensure_ascii=False))
    if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings):
        sys.exit(1)


if __name__ == "__main__":
    main()
