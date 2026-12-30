#!/usr/bin/env python3
"""Apache ZooKeeper (zoo.cfg) Security Configuration Auditor."""
import argparse, json, sys
from dataclasses import asdict, dataclass
from typing import Dict, List, Tuple

@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    line: int
    message: str
    remediation: str

def parse_zoo_cfg(text: str) -> Dict[str, Tuple[str, int]]:
    cfg: Dict[str, Tuple[str, int]] = {}
    for ln, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("!") or "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        cfg[k.strip()] = (v.strip(), ln)
    return cfg

def audit_zookeeper(text: str) -> List[Finding]:
    cfg = parse_zoo_cfg(text)
    findings: List[Finding] = []

    # ZK-001: 4lw.commands.whitelist=*
    lw_val, lw_ln = cfg.get("4lw.commands.whitelist", ("", 0))
    if lw_val == "*":
        findings.append(Finding("ZK-001", "HIGH", "4lw.commands.whitelist", lw_ln, "Wildcard 4-letter words ('4lw.commands.whitelist=*') exposes destructive/diagnostic commands.", "Restrict 4lw.commands.whitelist to 'stat,ruok,mntr' or disable."))

    # ZK-002: skipACL=yes
    skip_val, skip_ln = cfg.get("skipACL", ("no", 0))
    if skip_val.lower() in ("yes", "true", "1"):
        findings.append(Finding("ZK-002", "CRITICAL", "skipACL", skip_ln, "skipACL is enabled, bypassing all znode ACL enforcement.", "Remove skipACL or set skipACL=no."))

    # ZK-003: Missing SASL authProvider OR missing requireClientAuthScheme=sasl
    has_sasl = any(k.startswith("authProvider.") and "SASLAuthenticationProvider" in v for k, (v, _) in cfg.items())
    req_scheme, req_ln = cfg.get("requireClientAuthScheme", ("", 1))
    if not has_sasl or req_scheme.lower() != "sasl":
        findings.append(Finding("ZK-003", "HIGH", "requireClientAuthScheme", req_ln, "Mandatory SASL authentication is incomplete (requires both SASLAuthenticationProvider and requireClientAuthScheme=sasl).", "Configure authProvider.1=org.apache.zookeeper.server.auth.SASLAuthenticationProvider and requireClientAuthScheme=sasl."))

    # ZK-004: Plaintext clientPort exposed (even alongside secureClientPort)
    if "clientPort" in cfg:
        _, cp_ln = cfg["clientPort"]
        findings.append(Finding("ZK-004", "HIGH", "clientPort", cp_ln, "Plaintext clientPort is enabled (allows unencrypted client connections even if secureClientPort is also set).", "Remove clientPort and use only secureClientPort (e.g., 2281) with NettyServerCnxnFactory TLS."))

    # ZK-005: Quorum TLS disabled when cluster servers are defined
    has_cluster = any(k.startswith("server.") for k in cfg)
    ssl_q, sq_ln = cfg.get("sslQuorum", ("false", 1))
    if has_cluster and ssl_q.lower() != "true":
        findings.append(Finding("ZK-005", "HIGH", "sslQuorum", sq_ln, "Multi-node ZooKeeper quorum runs without sslQuorum=true.", "Set sslQuorum=true and configure quorum TLS keyStore/trustStore."))

    # ZK-006: AdminServer enabled on wildcard or unspecified address
    adm_en, adm_ln = cfg.get("admin.enableServer", ("true", 1))
    adm_addr, _ = cfg.get("admin.serverAddress", ("0.0.0.0", 1))
    if adm_en.lower() != "false" and adm_addr in ("0.0.0.0", "::", "*", "0:0:0:0:0:0:0:0", "[::]"):
        findings.append(Finding("ZK-006", "MEDIUM", "admin.serverAddress", adm_ln, f"AdminServer is enabled and bound to '{adm_addr}'.", "Set admin.enableServer=false or bind admin.serverAddress=127.0.0.1."))

    return findings

def run_self_test() -> int:
    hardened = """
# Hardened ZooKeeper config
tickTime=2000
dataDir=/var/lib/zookeeper
secureClientPort=2281
serverCnxnFactory=org.apache.zookeeper.server.NettyServerCnxnFactory
authProvider.1=org.apache.zookeeper.server.auth.SASLAuthenticationProvider
requireClientAuthScheme=sasl
sslQuorum=true
4lw.commands.whitelist=ruok,mntr
admin.enableServer=false
server.1=zk1.internal:2888:3888
"""
    vuln = """
tickTime=2000
clientPort=2181
secureClientPort=2281
authProvider.1=org.apache.zookeeper.server.auth.SASLAuthenticationProvider
4lw.commands.whitelist=*
skipACL=yes
admin.enableServer=true
admin.serverAddress=[::]
server.1=zk1:2888:3888
"""
    f1 = audit_zookeeper(hardened)
    assert len(f1) == 0, f"Hardened failed: {f1}"
    f2 = audit_zookeeper(vuln)
    ids = {f.rule_id for f in f2}
    assert {"ZK-001", "ZK-002", "ZK-003", "ZK-004", "ZK-005", "ZK-006"}.issubset(ids), f"Missing: {ids}"
    print("SELF-TEST PASSED: 2/2 Apache ZooKeeper zoo.cfg security audit suites verified (incl. requireClientAuthScheme, dual-port exposure, IPv6 wildcard).")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    text = open(args.file, encoding="utf-8").read() if args.file else sys.stdin.read()
    res = audit_zookeeper(text)
    if args.json:
        print(json.dumps([asdict(x) for x in res], indent=2, ensure_ascii=False))
    else:
        for f in res:
            print(f"[{f.severity}] {f.rule_id} ({f.key}, L{f.line}): {f.message}")
    sys.exit(1 if any(f.severity in ("CRITICAL", "HIGH") for f in res) else 0)

if __name__ == "__main__":
    main()
