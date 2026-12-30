#!/usr/bin/env python3
"""Fluent Bit (fluent-bit.conf) Observability Pipeline Security Auditor.

Audits [SERVICE], [INPUT], and [OUTPUT] sections for:
- FB-001 (HIGH): HTTP_Server On bound to 0.0.0.0 / :: (unauthenticated metrics/health endpoint exposed)
- FB-002 (CRITICAL): Remote [OUTPUT] (es, opensearch, http, forward, splunk, loki, kafka) with tls Off or omitted
- FB-003 (CRITICAL): tls.verify Off (disables TLS certificate verification -> MITM)
- FB-004 (CRITICAL): Hardcoded plaintext credential (HTTP_Passwd, Password, Shared_Key, Splunk_Token) instead of ${ENV_VAR}
- FB-005 (MEDIUM): tls.debug >= 3 (leaks verbose TLS/session metadata in logs)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple


REMOTE_OUTPUT_PLUGINS = {
    "es",
    "opensearch",
    "http",
    "forward",
    "splunk",
    "loki",
    "datadog",
    "syslog",
    "kafka",
    "gelf",
}

SECRET_KEYS = {"http_passwd", "password", "shared_key", "splunk_token", "apikey", "api_key"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    section: str
    line: int
    message: str
    remediation: str


def strip_fb_comment(raw: str) -> str:
    in_quote = False
    out: List[str] = []
    for ch in raw:
        if ch == '"':
            in_quote = not in_quote
        elif ch == "#" and not in_quote:
            break
        out.append(ch)
    return "".join(out).strip()


def parse_sections(text: str) -> List[Tuple[str, int, Dict[str, Tuple[str, int]]]]:
    sections: List[Tuple[str, int, Dict[str, Tuple[str, int]]]] = []
    cur_name = ""
    cur_line = 0
    cur_kv: Dict[str, Tuple[str, int]] = {}
    for ln, raw in enumerate(text.splitlines(), start=1):
        line = strip_fb_comment(raw)
        if not line:
            continue
        m = re.match(r"^\[([A-Za-z0-9_]+)\]$", line)
        if m:
            if cur_name:
                sections.append((cur_name, cur_line, cur_kv))
            cur_name = m.group(1).upper()
            cur_line = ln
            cur_kv = {}
            continue
        parts = line.split(None, 1)
        if len(parts) == 2 and cur_name:
            k, v = parts[0].strip().lower(), parts[1].strip()
            cur_kv[k] = (v, ln)
    if cur_name:
        sections.append((cur_name, cur_line, cur_kv))
    return sections


def _is_env_ref(val: str) -> bool:
    return bool(re.match(r"^\$\{[A-Za-z_][A-Za-z0-9_]*\}$", val.strip().strip('"').strip("'")))


def audit_fluentbit(text: str) -> List[Finding]:
    findings: List[Finding] = []
    sections = parse_sections(text)

    for sec_name, sec_line, kv in sections:
        if sec_name == "SERVICE":
            http_srv = kv.get("http_server", ("Off", sec_line))[0].lower()
            http_listen, listen_ln = kv.get("http_listen", ("0.0.0.0", sec_line))
            if http_srv in ("on", "true", "yes", "1") and http_listen.strip() in ("0.0.0.0", "::", "*"):
                findings.append(
                    Finding(
                        rule_id="FB-001",
                        severity="HIGH",
                        section="SERVICE",
                        line=listen_ln,
                        message=f"HTTP_Server On listens on '{http_listen}', exposing unauthenticated monitoring API.",
                        remediation="Set 'HTTP_Listen 127.0.0.1' or disable HTTP_Server.",
                    )
                )

        if sec_name == "INPUT" and "tls.verify" in kv:
            tv, tln = kv["tls.verify"]
            if tv.lower() in ("off", "false", "no", "0"):
                inp_plugin = kv.get("name", ("unknown", sec_line))[0].lower()
                findings.append(
                    Finding(
                        rule_id="FB-003",
                        severity="CRITICAL",
                        section=f"INPUT:{inp_plugin}",
                        line=tln,
                        message=f"Input '{inp_plugin}' sets 'tls.verify {tv}', enabling trivial MITM attacks.",
                        remediation="Set 'tls.verify On' and provide a valid 'tls.ca_file'.",
                    )
                )

        if sec_name == "OUTPUT":
            plugin = kv.get("name", ("unknown", sec_line))[0].lower()
            label = f"OUTPUT:{plugin}"

            # FB-002: TLS required on remote outputs
            host_val = kv.get("host", ("", sec_line))[0].lower()
            if plugin in REMOTE_OUTPUT_PLUGINS and host_val not in ("127.0.0.1", "localhost", "::1"):
                tls_val, tls_ln = kv.get("tls", ("off", sec_line))
                if tls_val.lower() not in ("on", "true", "yes", "1"):
                    findings.append(
                        Finding(
                            rule_id="FB-002",
                            severity="CRITICAL",
                            section=label,
                            line=tls_ln,
                            message=f"Remote output '{plugin}' has TLS disabled/omitted ('tls {tls_val}').",
                            remediation="Enable 'tls On' and configure CA verification ('tls.ca_file').",
                        )
                    )

            # FB-003: tls.verify Off
            if "tls.verify" in kv:
                tv, tln = kv["tls.verify"]
                if tv.lower() in ("off", "false", "no", "0"):
                    findings.append(
                        Finding(
                            rule_id="FB-003",
                            severity="CRITICAL",
                            section=label,
                            line=tln,
                            message=f"Output '{plugin}' sets 'tls.verify {tv}', enabling trivial MITM attacks.",
                            remediation="Set 'tls.verify On' and provide a valid 'tls.ca_file'.",
                        )
                    )

            # FB-005: high tls.debug
            if "tls.debug" in kv:
                dv, dln = kv["tls.debug"]
                try:
                    if int(dv) >= 3:
                        findings.append(
                            Finding(
                                rule_id="FB-005",
                                severity="MEDIUM",
                                section=label,
                                line=dln,
                                message=f"Output '{plugin}' sets 'tls.debug {dv}', risking sensitive TLS metadata leaks.",
                                remediation="Set 'tls.debug 1' or remove in production.",
                            )
                        )
                except ValueError:
                    pass

        # FB-004: Hardcoded secrets in any section
        for k, (v, kln) in kv.items():
            if k in SECRET_KEYS and v and not _is_env_ref(v):
                findings.append(
                    Finding(
                        rule_id="FB-004",
                        severity="CRITICAL",
                        section=sec_name,
                        line=kln,
                        message=f"Hardcoded plaintext secret in directive '{k}' (should reference ${{ENV_VAR}}).",
                        remediation=f"Replace literal value in '{k}' with an environment variable reference like ${{SECRET_VAR}}.",
                    )
                )

    return findings


def run_self_test() -> int:
    hardened = """
    [SERVICE]
        HTTP_Server  On
        HTTP_Listen  127.0.0.1
        HTTP_Port    2020

    [OUTPUT]
        Name         es
        Match        *
        Host         logs.internal
        HTTP_User    fluent
        HTTP_Passwd  ${ES_PASSWORD}
        tls          On # tls Off in comment
        tls.verify   On
        tls.ca_file  /etc/ssl/certs/ca.pem
    """
    assert audit_fluentbit(hardened) == [], f"Unexpected findings: {audit_fluentbit(hardened)}"

    vuln = """
    [SERVICE]
        HTTP_Server  On
        HTTP_Listen  0.0.0.0

    [OUTPUT]
        Name         opensearch
        Match        *
        Host         10.0.0.10
        HTTP_Passwd  SuperSecret123
        tls          Off
        tls.verify   Off
        tls.debug    4
    """
    ids = {f.rule_id for f in audit_fluentbit(vuln)}
    assert {"FB-001", "FB-002", "FB-003", "FB-004", "FB-005"}.issubset(ids), ids

    print("SELF-TEST PASSED: 2/2 Fluent Bit security audit suites verified.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Fluent Bit fluent-bit.conf security")
    parser.add_argument("config", nargs="?", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.config:
        parser.error("Provide path to fluent-bit.conf or --self-test")
    findings = audit_fluentbit(args.config.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"total": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        if not findings:
            print("OK: 0 findings.")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.section}:{f.line}) {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
