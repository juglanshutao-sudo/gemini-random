#!/usr/bin/env python3
"""ClickHouse (users.xml) Access Control & Authentication Security Auditor.

Uses Python's xml.etree.ElementTree (ignoring XML comments safely) to audit:
- CH-001 (CRITICAL): Empty <password></password> or missing password tag on active user
- CH-002 (HIGH): Plaintext <password> instead of <password_sha256_hex> / <password_double_sha1_hex>
- CH-003 (CRITICAL): Open network wildcard (<ip>::/0</ip> or <ip>0.0.0.0/0</ip>) on 'default' or privileged user
- CH-004 (HIGH): <access_management>1</access_management> enabled on 'default' user
- CH-005 (MEDIUM): Profile with <readonly>0</readonly> assigned to guest/readonly-named user
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List


@dataclass
class Finding:
    rule_id: str
    severity: str
    user: str
    message: str
    remediation: str


def _text(elem: ET.Element | None) -> str:
    if elem is None or elem.text is None:
        return ""
    return elem.text.strip()


def audit_clickhouse_users(xml_text: str) -> List[Finding]:
    findings: List[Finding] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        findings.append(
            Finding(
                rule_id="CH-000",
                severity="HIGH",
                user="<xml>",
                message=f"XML parse error: {exc}",
                remediation="Fix malformed ClickHouse users.xml syntax.",
            )
        )
        return findings

    # Map profiles -> readonly setting
    profile_readonly: Dict[str, str] = {}
    profiles_node = root.find("profiles")
    if profiles_node is not None:
        for prof in profiles_node:
            ro = _text(prof.find("readonly"))
            profile_readonly[prof.tag] = ro

    users_node = root.find("users")
    if users_node is None:
        return findings

    for user_elem in users_node:
        if user_elem.attrib.get("remove") in ("1", "true"):
            continue
        uname = user_elem.tag
        pw_plain = user_elem.find("password")
        pw_sha256 = user_elem.find("password_sha256_hex")
        pw_dsha1 = user_elem.find("password_double_sha1_hex")
        no_pw = user_elem.find("no_password")
        kerb = user_elem.find("kerberos")
        ldap = user_elem.find("ldap")

        has_hashed = bool(_text(pw_sha256) or _text(pw_dsha1) or kerb is not None or ldap is not None)

        # CH-001: no_password or empty password
        if no_pw is not None or (pw_plain is not None and not _text(pw_plain) and not has_hashed):
            findings.append(
                Finding(
                    rule_id="CH-001",
                    severity="CRITICAL",
                    user=uname,
                    message=f"User '{uname}' has an empty password or <no_password/> enabled.",
                    remediation="Set a strong <password_sha256_hex> hash or disable the default user.",
                )
            )
        elif pw_plain is None and not has_hashed:
            findings.append(
                Finding(
                    rule_id="CH-001",
                    severity="CRITICAL",
                    user=uname,
                    message=f"User '{uname}' has no password authentication element configured.",
                    remediation="Configure <password_sha256_hex> for this user.",
                )
            )
        elif pw_plain is not None and _text(pw_plain):
            # CH-002: plaintext password
            findings.append(
                Finding(
                    rule_id="CH-002",
                    severity="HIGH",
                    user=uname,
                    message=f"User '{uname}' stores a plaintext <password> in users.xml.",
                    remediation="Replace <password> with <password_sha256_hex>.",
                )
            )

        # CH-003: wildcard network <ip>::/0</ip> or 0.0.0.0/0
        nets = user_elem.find("networks")
        if nets is not None:
            ips = [_text(el) for tag in ("ip", "host", "host_regexp") for el in nets.findall(tag)]
            if any(ip in ("::/0", "0.0.0.0/0", "::", "0.0.0.0", ".*", "^.*$") for ip in ips):
                findings.append(
                    Finding(
                        rule_id="CH-003",
                        severity="CRITICAL" if uname in ("default", "admin") else "HIGH",
                        user=uname,
                        message=f"User '{uname}' allows connections from wildcard network ({ips}).",
                        remediation="Restrict <networks><ip> to loopback (127.0.0.1/::1) or trusted internal CIDRs.",
                    )
                )

        # CH-004: access_management=1 on default user
        am = _text(user_elem.find("access_management"))
        if uname == "default" and am.lower() in ("1", "true"):
            findings.append(
                Finding(
                    rule_id="CH-004",
                    severity="HIGH",
                    user=uname,
                    message="Built-in 'default' user has <access_management>1</access_management> (full RBAC superuser).",
                    remediation="Disable access_management on 'default' and use a dedicated named admin account.",
                )
            )

        # CH-005: guest/readonly user assigned writable profile
        prof_name = _text(user_elem.find("profile"))
        if any(tok in uname.lower() for tok in ("readonly", "guest", "viewer")) and prof_name in profile_readonly:
            if profile_readonly[prof_name] == "0":
                findings.append(
                    Finding(
                        rule_id="CH-005",
                        severity="MEDIUM",
                        user=uname,
                        message=f"Read-only/guest user '{uname}' uses profile '{prof_name}' with <readonly>0</readonly>.",
                        remediation="Assign a profile with <readonly>1</readonly> or <readonly>2</readonly>.",
                    )
                )

    return findings


def run_self_test() -> int:
    hardened = """
    <clickhouse>
      <profiles>
        <readonly_prof><readonly>1</readonly></readonly_prof>
      </profiles>
      <users>
        <!-- <default><password></password></default> -->
        <analyst>
          <password_sha256_hex>e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855</password_sha256_hex>
          <networks><ip>10.0.0.0/8</ip></networks>
          <profile>readonly_prof</profile>
        </analyst>
      </users>
    </clickhouse>
    """
    assert audit_clickhouse_users(hardened) == [], f"Unexpected findings: {audit_clickhouse_users(hardened)}"

    vuln = """
    <clickhouse>
      <profiles>
        <default_prof><readonly>0</readonly></default_prof>
      </profiles>
      <users>
        <default>
          <password></password>
          <networks><ip>::/0</ip></networks>
          <access_management>1</access_management>
        </default>
        <readonly_guest>
          <password>plaintext123</password>
          <networks><ip>127.0.0.1</ip></networks>
          <profile>default_prof</profile>
        </readonly_guest>
      </users>
    </clickhouse>
    """
    ids = {f.rule_id for f in audit_clickhouse_users(vuln)}
    assert {"CH-001", "CH-002", "CH-003", "CH-004", "CH-005"}.issubset(ids), ids

    print("SELF-TEST PASSED: 2/2 ClickHouse users.xml security audit suites verified.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit ClickHouse users.xml security")
    parser.add_argument("xml_file", nargs="?", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.xml_file:
        parser.error("Provide path to users.xml or --self-test")
    findings = audit_clickhouse_users(args.xml_file.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"total": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        if not findings:
            print("OK: 0 findings.")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (user:{f.user}) {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
