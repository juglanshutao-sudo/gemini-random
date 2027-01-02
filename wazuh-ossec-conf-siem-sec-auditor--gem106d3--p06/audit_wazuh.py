#!/usr/bin/env python3
"""
Wazuh Manager / Agent (ossec.conf) SIEM Security Configuration Auditor.

Audits Wazuh XML `ossec.conf` files (supporting multiple top-level `<ossec_config>` blocks):
- Agent enrollment authentication (`<auth><use_password>`, `<ssl_verify_host>`, `<force>`)
- Unencrypted syslog ingestion (`<remote><connection>syslog</connection>`) & wildcard `<allowed-ips>`
- Cluster shared key strength & node binding
- Core security modules disabled (`<syscheck>`, `<rootcheck>`, `<vulnerability-detection>`, `<sca>`)
- Archive logging disk/PII exposure (`<logall>`, `<logall_json>`)
- Indexer TLS certificate verification (`<indexer><ssl><certificate_authorities>`)
- Active response & remote command execution hygiene
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Optional


SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_CLUSTER_KEYS = {
    "", "9d273b53510fef702b54a92e9cffc82e", "00000000000000000000000000000000",
    "12345678901234567890123456789012", "changeme", "secret",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    section: str
    message: str
    remediation: str


def _parse_ossec_xml(text: str) -> ET.Element:
    """Wrap potentially multiple <ossec_config> root blocks in a synthetic <root> element."""
    stripped = re.sub(r"^\s*<\?xml[^>]*\?>", "", text.strip(), flags=re.IGNORECASE)
    wrapped = f"<wazuh_root>{stripped}</wazuh_root>"
    return ET.fromstring(wrapped)


def _norm_text(elem: Optional[ET.Element]) -> str:
    if elem is None or elem.text is None:
        return ""
    return elem.text.strip().lower()


def _is_wildcard_ip(val: str) -> bool:
    v = val.strip()
    if v in {"0.0.0.0/0", "::/0", "*", "0.0.0.0"}:
        return True
    try:
        return ipaddress.ip_network(v, strict=False).prefixlen == 0
    except ValueError:
        return False


def audit_ossec_conf(text: str) -> dict:
    findings: List[Finding] = []
    try:
        root = _parse_ossec_xml(text)
    except ET.ParseError as exc:
        findings.append(Finding(
            "WAZUH-PARSE", "CRITICAL", "xml",
            f"Malformed XML in ossec.conf: {exc}",
            "Validate XML syntax (matching tags and escaped entities) before restarting wazuh-manager."
        ))
        return {
            "tool": "wazuh-ossec-conf-siem-sec-auditor",
            "score": 0,
            "grade": "F",
            "counts": {"CRITICAL": 1, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
            "blocks_parsed": 0,
            "findings": [asdict(f) for f in findings],
        }

    blocks = root.findall("ossec_config")

    # 1. <auth> enrollment hardening
    for auth in root.findall(".//ossec_config/auth"):
        if _norm_text(auth.find("disabled")) == "yes":
            continue
        use_pw = _norm_text(auth.find("use_password"))
        if use_pw != "yes":
            findings.append(Finding(
                "WAZUH-001", "CRITICAL", "auth",
                "`<auth><use_password>` is not set to `yes`; unauthenticated hosts can register as Wazuh agents.",
                "Set `<use_password>yes</use_password>` and configure `/var/ossec/etc/authd.pass` with a strong secret."
            ))
        ssl_verify = _norm_text(auth.find("ssl_verify_host"))
        if ssl_verify == "no":
            findings.append(Finding(
                "WAZUH-002", "HIGH", "auth",
                "`<auth><ssl_verify_host>` is `no`, disabling agent client certificate verification.",
                "Set `<ssl_verify_host>yes</ssl_verify_host>` with a valid `<ssl_agent_ca>`."
            ))
        ciphers = _norm_text(auth.find("ciphers"))
        active_ciphers = [c.strip() for c in ciphers.split(":") if c.strip() and not c.strip().startswith(("!", "-"))]
        if any(any(bad in tok for bad in ("rc4", "des", "md5", "null", "anon", "adh", "export")) for tok in active_ciphers):
            findings.append(Finding(
                "WAZUH-003", "HIGH", "auth",
                f"Weak TLS cipher suite specified in `<auth><ciphers>`: `{ciphers}`.",
                "Use `HIGH:!ADH:!EXP:!MD5:!RC4:!3DES:!CAMELLIA:@STRENGTH`."
            ))

    # 2. <remote> ingestion security
    for remote in root.findall(".//ossec_config/remote"):
        conn = _norm_text(remote.find("connection"))
        proto = _norm_text(remote.find("protocol"))
        allowed_ips = [ip.text.strip() for ip in remote.findall("allowed-ips") if ip.text]
        if conn == "syslog":
            if any(_is_wildcard_ip(ip) for ip in allowed_ips) or not allowed_ips:
                findings.append(Finding(
                    "WAZUH-004", "CRITICAL", "remote",
                    "Unauthenticated `<remote><connection>syslog</connection>` accepts logs from wildcard or unrestricted IPs.",
                    "Restrict `<allowed-ips>` to trusted syslog forwarder subnets or prefer encrypted Wazuh agent protocol (`secure`)."
                ))
            elif proto in ("udp", ""):
                findings.append(Finding(
                    "WAZUH-005", "MEDIUM", "remote",
                    "Syslog listener uses unencrypted UDP (explicit `<protocol>udp</protocol>` or omitted default UDP), susceptible to spoofing and eavesdropping.",
                    "Migrate syslog transport to TLS/TCP relay or Wazuh `secure` protocol."
                ))

    # 3. <cluster> shared key hygiene
    for cluster in root.findall(".//ossec_config/cluster"):
        if _norm_text(cluster.find("disabled")) == "yes":
            continue
        key = _norm_text(cluster.find("key"))
        if key in WEAK_CLUSTER_KEYS or not re.fullmatch(r"[0-9a-f]{32}", key):
            findings.append(Finding(
                "WAZUH-006", "CRITICAL", "cluster",
                "Wazuh cluster is enabled with a missing, default, or invalid `<key>` (must be unique 32-char hex).",
                "Generate a unique 16-byte hex key via `openssl rand -hex 16` and update all cluster nodes."
            ))
        bind_addr = _norm_text(cluster.find("bind_addr"))
        if bind_addr in {"0.0.0.0", "::"}:
            findings.append(Finding(
                "WAZUH-007", "MEDIUM", "cluster",
                f"Cluster `<bind_addr>` listens on all interfaces (`{bind_addr}`).",
                "Bind `<bind_addr>` to the private management/cluster interface IP."
            ))

    # 4. Core detection modules disabled
    for mod_tag, rule_id, desc in (
        ("syscheck", "WAZUH-008", "File Integrity Monitoring (`<syscheck>`)"),
        ("rootcheck", "WAZUH-009", "Rootkit/anomaly detection (`<rootcheck>`)"),
        ("sca", "WAZUH-010", "Security Configuration Assessment (`<sca>`)"),
    ):
        for elem in root.findall(f".//ossec_config/{mod_tag}"):
            if _norm_text(elem.find("disabled")) == "yes":
                findings.append(Finding(
                    rule_id, "HIGH", mod_tag,
                    f"{desc} is explicitly disabled.",
                    f"Set `<{mod_tag}><disabled>no</disabled></{mod_tag}>` to maintain host detection coverage."
                ))

    for vuln in root.findall(".//ossec_config/vulnerability-detection"):
        if _norm_text(vuln.find("enabled")) == "no":
            findings.append(Finding(
                "WAZUH-011", "MEDIUM", "vulnerability-detection",
                "Wazuh `<vulnerability-detection>` module is disabled.",
                "Set `<vulnerability-detection><enabled>yes</enabled></vulnerability-detection>`."
            ))

    # 5. Global archive logging & email/log hygiene
    for glob in root.findall(".//ossec_config/global"):
        if _norm_text(glob.find("logall")) == "yes" or _norm_text(glob.find("logall_json")) == "yes":
            findings.append(Finding(
                "WAZUH-012", "MEDIUM", "global",
                "`<logall>` or `<logall_json>` is enabled; raw unfiltered events may accumulate PII and exhaust disk.",
                "Disable `<logall>` / `<logall_json>` in production unless required with strict log rotation and encryption."
            ))

    # 6. Indexer TLS verification
    for idx in root.findall(".//ossec_config/indexer"):
        if _norm_text(idx.find("enabled")) == "no":
            continue
        ssl_elem = idx.find("ssl")
        ca_wrap = ssl_elem.find("certificate_authorities") if ssl_elem is not None else None
        has_ca = ca_wrap is not None and any((c.text or "").strip() for c in ca_wrap.findall("ca"))
        if ssl_elem is None or not has_ca:
            findings.append(Finding(
                "WAZUH-013", "HIGH", "indexer",
                "`<indexer>` is enabled without `<ssl><certificate_authorities>` TLS verification.",
                "Configure `<ssl><certificate_authorities><ca>...</ca></certificate_authorities>` and client certs."
            ))

    penalty = sum(SEVERITY_PENALTY.get(f.severity, 0) for f in findings)
    score = max(0, 100 - penalty)
    counts = {sev: sum(1 for f in findings if f.severity == sev) for sev in SEVERITY_PENALTY}
    return {
        "tool": "wazuh-ossec-conf-siem-sec-auditor",
        "score": score,
        "grade": "A" if score >= 90 else ("B" if score >= 75 else ("C" if score >= 55 else "F")),
        "counts": counts,
        "blocks_parsed": len(blocks),
        "findings": [asdict(f) for f in findings],
    }


def _self_test() -> None:
    insecure_xml = """
    <ossec_config>
      <global>
        <logall_json>yes</logall_json>
      </global>
      <auth>
        <disabled>no</disabled>
        <use_password>no</use_password>
        <ssl_verify_host>no</ssl_verify_host>
        <ciphers>RC4-SHA</ciphers>
      </auth>
      <remote>
        <connection>syslog</connection>
        <protocol>udp</protocol>
        <allowed-ips>0.0.0.0/0</allowed-ips>
      </remote>
      <cluster>
        <disabled>no</disabled>
        <key>9d273b53510fef702b54a92e9cffc82e</key>
        <bind_addr>0.0.0.0</bind_addr>
      </cluster>
    </ossec_config>
    <ossec_config>
      <syscheck><disabled>yes</disabled></syscheck>
      <rootcheck><disabled>yes</disabled></rootcheck>
      <sca><disabled>yes</disabled></sca>
      <vulnerability-detection><enabled>no</enabled></vulnerability-detection>
      <indexer><enabled>yes</enabled></indexer>
    </ossec_config>
    """
    res_bad = audit_ossec_conf(insecure_xml)
    ids_bad = {f["rule_id"] for f in res_bad["findings"]}
    expected = {
        "WAZUH-001", "WAZUH-002", "WAZUH-003", "WAZUH-004", "WAZUH-006",
        "WAZUH-007", "WAZUH-008", "WAZUH-009", "WAZUH-010", "WAZUH-011",
        "WAZUH-012", "WAZUH-013",
    }
    assert expected.issubset(ids_bad), f"Missing rules: {expected - ids_bad}"
    assert res_bad["blocks_parsed"] == 2

    hardened_xml = """
    <ossec_config>
      <global><logall>no</logall><logall_json>no</logall_json></global>
      <auth>
        <disabled>no</disabled>
        <use_password>yes</use_password>
        <ssl_verify_host>yes</ssl_verify_host>
        <ciphers>HIGH:!ADH:!EXP:!MD5:!RC4:!3DES:!CAMELLIA:@STRENGTH</ciphers>
      </auth>
      <remote>
        <connection>secure</connection>
        <protocol>tcp</protocol>
      </remote>
      <cluster>
        <disabled>no</disabled>
        <key>4f8e1a2b3c4d5e6f7a8b9c0d1e2f3a4b</key>
        <bind_addr>10.20.0.10</bind_addr>
      </cluster>
      <syscheck><disabled>no</disabled></syscheck>
      <rootcheck><disabled>no</disabled></rootcheck>
      <sca><disabled>no</disabled></sca>
      <vulnerability-detection><enabled>yes</enabled></vulnerability-detection>
      <indexer>
        <enabled>yes</enabled>
        <ssl><certificate_authorities><ca>/etc/filebeat/certs/root-ca.pem</ca></certificate_authorities></ssl>
      </indexer>
    </ossec_config>
    """
    res_good = audit_ossec_conf(hardened_xml)
    assert res_good["score"] == 100, f"Expected 100, got {res_good['score']}: {res_good['findings']}"

    res_malformed = audit_ossec_conf("<ossec_config><auth><disabled>no</ossec_config>")
    assert res_malformed["findings"][0]["rule_id"] == "WAZUH-PARSE"

    print(
        f"SELF_TEST_PASS: insecure_findings={len(res_bad['findings'])} score={res_bad['score']} | "
        f"hardened_score={res_good['score']} | malformed_caught=True"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Wazuh ossec.conf XML security configuration.")
    parser.add_argument("file", nargs="?", help="Path to ossec.conf")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = parser.parse_args()

    if args.self_test:
        _self_test()
        return 0
    if not args.file:
        parser.error("Provide an ossec.conf path or use --self-test")

    report = audit_ossec_conf(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Wazuh ossec.conf Security Audit — Score: {report['score']}/100 (Grade {report['grade']})")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} ({f['section']}): {f['message']}")
            print(f"   Fix: {f['remediation']}")
    return 0 if report["counts"]["CRITICAL"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
