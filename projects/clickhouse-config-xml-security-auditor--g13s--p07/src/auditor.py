#!/usr/bin/env python3
"""ClickHouse config.xml & users.xml Security Auditor CLI."""
import argparse
import json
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


def audit_clickhouse_xml(text: str, filename: str = "config.xml") -> List[Finding]:
    root = ET.fromstring(text)
    findings: List[Finding] = []

    def add(rid, sev, title, xpath, val, rem):
        findings.append(Finding(rid, sev, title, filename, xpath, val, rem))

    # 1. Wildcard listen_host without HTTPS
    listen_hosts = [(el.text or "").strip() for el in root.findall(".//listen_host")]
    has_https = root.find(".//https_port") is not None
    has_http = root.find(".//http_port") is not None
    if any(h in ("0.0.0.0", "::") for h in listen_hosts):
        if has_http and not has_https:
            add("CHK-001", "HIGH", "Wildcard listen_host with unencrypted http_port and no https_port",
                "//listen_host", ",".join(listen_hosts), "Bind listen_host to 127.0.0.1 or enable https_port / tcp_port_secure with TLS.")

    # 2. SSL verificationMode=none
    for el in root.findall(".//verificationMode"):
        val = (el.text or "").strip().lower()
        if val == "none":
            add("CHK-002", "HIGH", "OpenSSL TLS verificationMode set to none",
                "//verificationMode", val, "Set <verificationMode>strict</verificationMode>.")

    # 3. display_secrets_in_show_and_select enabled
    for el in root.findall(".//display_secrets_in_show_and_select"):
        val = (el.text or "").strip().lower()
        if val in ("1", "true"):
            add("CHK-003", "HIGH", "Secrets exposed in SHOW/SELECT queries",
                "//display_secrets_in_show_and_select", val, "Set <display_secrets_in_show_and_select>0</display_secrets_in_show_and_select>.")

    # 4. Users checks (default empty password, plaintext password, wildcard network, access_management on default)
    users_node = root.find(".//users")
    if users_node is not None:
        for user_el in list(users_node):
            uname = user_el.tag
            pw_el = user_el.find("password")
            pw_sha = user_el.find("password_sha256_hex")
            pw_double = user_el.find("password_double_sha1_hex")
            if pw_el is not None:
                pw_val = (pw_el.text or "").strip()
                if pw_val == "":
                    add("CHK-004", "CRITICAL", f"User '{uname}' has an empty password",
                        f"//users/{uname}/password", "<empty>", "Set a strong <password_sha256_hex> or remove the default user.")
                else:
                    add("CHK-005", "MEDIUM", f"User '{uname}' stores plaintext password in XML",
                        f"//users/{uname}/password", "<redacted>", "Replace <password> with <password_sha256_hex>.")
            elif pw_sha is None and pw_double is None and user_el.find("no_password") is not None:
                add("CHK-004", "CRITICAL", f"User '{uname}' configured with <no_password/>",
                    f"//users/{uname}/no_password", "true", "Require authentication via <password_sha256_hex>.")

            for ip_el in user_el.findall("./networks/ip"):
                ip = (ip_el.text or "").strip()
                if ip in ("::/0", "0.0.0.0/0"):
                    add("CHK-006", "HIGH", f"User '{uname}' allows connections from any IP ({ip})",
                        f"//users/{uname}/networks/ip", ip, "Restrict <networks><ip> to internal CIDR ranges or loopback.")

            am_el = user_el.find("access_management")
            if uname == "default" and am_el is not None and (am_el.text or "").strip() in ("1", "true"):
                add("CHK-007", "HIGH", "Default user granted SQL access_management privileges",
                    "//users/default/access_management", (am_el.text or "").strip(), "Create a dedicated admin user and disable access_management on default.")

    # 5. Remote servers plaintext passwords
    for el in root.findall(".//remote_servers//password"):
        if (el.text or "").strip():
            add("CHK-008", "MEDIUM", "Plaintext password in remote_servers cluster configuration",
                "//remote_servers//password", "<redacted>", "Use <secret> or environment/vault substitution instead of inline plaintext passwords.")

    # 6. Interserver HTTP without credentials
    if root.find(".//interserver_http_port") is not None and root.find(".//interserver_http_credentials") is None:
        add("CHK-009", "MEDIUM", "Interserver replication port lacks interserver_http_credentials",
            "//interserver_http_port", "enabled", "Configure <interserver_http_credentials> with username/password or TLS.")

    return findings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit ClickHouse config.xml/users.xml for security misconfigurations.")
    parser.add_argument("config", help="Path to config.xml or users.xml")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    p = Path(args.config)
    findings = audit_clickhouse_xml(p.read_text(encoding="utf-8"), str(p))
    if args.format == "json":
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.xpath}) {f.title}")
        if not findings:
            print("OK: No security findings detected.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
