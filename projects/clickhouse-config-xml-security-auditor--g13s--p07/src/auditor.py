#!/usr/bin/env python3
"""ClickHouse config.xml & users.xml Security Auditor CLI (V2)."""
import argparse
import ipaddress
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List


@dataclass
class Finding:
    rule_id: str
    severity: str
    title: str
    file: str
    xpath: str
    value: str
    remediation: str


def _is_wildcard_ip(val: str) -> bool:
    try:
        ip = ipaddress.ip_address(val)
        return ip.is_unspecified
    except ValueError:
        return val in ("0.0.0.0", "::", "::0")


def _is_wildcard_cidr(val: str) -> bool:
    try:
        net = ipaddress.ip_network(val, strict=False)
        return net.prefixlen == 0
    except ValueError:
        return val in ("::/0", "0.0.0.0/0")


def audit_clickhouse_xml(text: str, filename: str = "config.xml") -> List[Finding]:
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", text, re.IGNORECASE):
        raise ValueError("Unsafe XML DTD/ENTITY declaration rejected (XXE/Billion-Laughs protection)")
    root = ET.fromstring(text)
    findings: List[Finding] = []

    def add(rid, sev, title, xpath, val, rem):
        findings.append(Finding(rid, sev, title, filename, xpath, val, rem))

    # 1. Wildcard listen_host with unencrypted http_port or tcp_port (even if https_port also exists)
    listen_hosts = [(el.text or "").strip() for el in root.findall(".//listen_host")]
    has_http = root.find(".//http_port") is not None
    has_tcp = root.find(".//tcp_port") is not None
    if any(_is_wildcard_ip(h) for h in listen_hosts) and (has_http or has_tcp):
        ports = [p for p, ok in (("http_port", has_http), ("tcp_port", has_tcp)) if ok]
        add("CHK-001", "HIGH", f"Wildcard listen_host exposes unencrypted {'/'.join(ports)}",
            "//listen_host", ",".join(listen_hosts), "Bind listen_host to 127.0.0.1/private IP or disable cleartext http_port/tcp_port in favor of https_port/tcp_port_secure.")

    # 2. SSL verificationMode=none or relaxed
    for el in root.findall(".//verificationMode"):
        val = (el.text or "").strip().lower()
        if val == "none":
            add("CHK-002", "HIGH", "OpenSSL TLS verificationMode set to none",
                "//verificationMode", val, "Set <verificationMode>strict</verificationMode>.")
        elif val == "relaxed":
            add("CHK-002", "MEDIUM", "OpenSSL TLS verificationMode set to relaxed",
                "//verificationMode", val, "Set <verificationMode>strict</verificationMode>.")

    # 3. display_secrets_in_show_and_select
    for el in root.findall(".//display_secrets_in_show_and_select"):
        val = (el.text or "").strip().lower()
        if val in ("1", "true"):
            add("CHK-003", "HIGH", "Secrets exposed in SHOW/SELECT queries",
                "//display_secrets_in_show_and_select", val, "Set <display_secrets_in_show_and_select>0</display_secrets_in_show_and_select>.")

    # 4. Users authentication, empty hashes, wildcard networks, access_management
    users_node = root.find(".//users")
    if users_node is not None:
        for user_el in list(users_node):
            uname = user_el.tag
            pw_el = user_el.find("password")
            pw_sha = user_el.find("password_sha256_hex")
            pw_double = user_el.find("password_double_sha1_hex")
            no_pw = user_el.find("no_password")
            if no_pw is not None:
                add("CHK-004", "CRITICAL", f"User '{uname}' configured with <no_password/>",
                    f"//users/{uname}/no_password", "true", "Require authentication via <password_sha256_hex>.")
            elif pw_el is not None:
                pw_val = (pw_el.text or "").strip()
                if pw_val == "":
                    add("CHK-004", "CRITICAL", f"User '{uname}' has an empty password",
                        f"//users/{uname}/password", "<empty>", "Set a strong <password_sha256_hex> or remove the default user.")
                else:
                    add("CHK-005", "MEDIUM", f"User '{uname}' stores plaintext password in XML",
                        f"//users/{uname}/password", "<redacted>", "Replace <password> with <password_sha256_hex>.")
            elif pw_sha is not None:
                hval = (pw_sha.text or "").strip()
                if not re.fullmatch(r"[0-9a-fA-F]{64}", hval):
                    add("CHK-004", "CRITICAL", f"User '{uname}' has empty or invalid password_sha256_hex",
                        f"//users/{uname}/password_sha256_hex", "<invalid>", "Provide a valid 64-char SHA-256 hex digest.")
            elif pw_double is not None:
                hval = (pw_double.text or "").strip()
                if not re.fullmatch(r"[0-9a-fA-F]{40}", hval):
                    add("CHK-004", "CRITICAL", f"User '{uname}' has empty or invalid password_double_sha1_hex",
                        f"//users/{uname}/password_double_sha1_hex", "<invalid>", "Provide a valid 40-char double-SHA1 hex digest.")
            else:
                add("CHK-004", "CRITICAL", f"User '{uname}' has no authentication element configured",
                    f"//users/{uname}", "<missing auth>", "Configure <password_sha256_hex> for every user.")

            for ip_el in user_el.findall("./networks/ip"):
                ip = (ip_el.text or "").strip()
                if _is_wildcard_cidr(ip):
                    add("CHK-006", "HIGH", f"User '{uname}' allows connections from any IP ({ip})",
                        f"//users/{uname}/networks/ip", ip, "Restrict <networks><ip> to internal CIDR ranges.")

            am_el = user_el.find("access_management")
            if uname == "default" and am_el is not None and (am_el.text or "").strip() in ("1", "true"):
                add("CHK-007", "HIGH", "Default user granted SQL access_management privileges",
                    "//users/default/access_management", (am_el.text or "").strip(), "Create a dedicated admin user and disable access_management on default.")

    # 5. Profiles readonly=0 check on default profile
    profiles_node = root.find(".//profiles")
    if profiles_node is not None:
        for prof_el in list(profiles_node):
            ro_el = prof_el.find("readonly")
            if prof_el.tag == "default" and ro_el is not None and (ro_el.text or "").strip() == "0":
                add("CHK-010", "MEDIUM", "Default profile explicitly allows writes (readonly=0)",
                    "//profiles/default/readonly", "0", "Set readonly=1 on default profile and grant write access to dedicated roles.")

    # 6. Remote servers plaintext passwords
    for el in root.findall(".//remote_servers//password"):
        if (el.text or "").strip():
            add("CHK-008", "MEDIUM", "Plaintext password in remote_servers cluster configuration",
                "//remote_servers//password", "<redacted>", "Use <secret> or external secret substitution.")

    # 7. Interserver HTTP without credentials
    if root.find(".//interserver_http_port") is not None and root.find(".//interserver_http_credentials") is None:
        add("CHK-009", "MEDIUM", "Interserver replication port lacks interserver_http_credentials",
            "//interserver_http_port", "enabled", "Configure <interserver_http_credentials> or interserver_https_port.")

    return findings


def to_sarif(findings: List[Finding]) -> dict:
    sev_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {"driver": {"name": "clickhouse-security-auditor", "version": "2.0.0"}},
            "results": [{
                "ruleId": f.rule_id,
                "level": sev_map.get(f.severity, "warning"),
                "message": {"text": f"{f.title} ({f.xpath}). {f.remediation}"},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.file}}}]
            } for f in findings]
        }]
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit ClickHouse config.xml/users.xml for security misconfigurations.")
    parser.add_argument("config", help="Path to config.xml or users.xml")
    parser.add_argument("--format", choices=["text", "json", "sarif"], default="text")
    parser.add_argument("--fail-on", choices=["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"], default="HIGH")
    args = parser.parse_args(argv)

    try:
        text = Path(args.config).read_text(encoding="utf-8")
        findings = audit_clickhouse_xml(text, str(args.config))
    except (OSError, UnicodeDecodeError, ET.ParseError, ValueError) as exc:
        print(f"Error auditing XML: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    elif args.format == "sarif":
        print(json.dumps(to_sarif(findings), indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.xpath}) {f.title}")
        if not findings:
            print("OK: No security findings detected.")
    order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "NONE": 99}
    return 1 if any(order.get(f.severity, 0) >= order[args.fail_on] for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
