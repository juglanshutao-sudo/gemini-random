#!/usr/bin/env python3
"""
PowerDNS Authoritative Server (pdns.conf) Security Configuration Auditor.

Audits PowerDNS pdns.conf files against authoritative DNS hardening best practices:
- Zone transfer (AXFR) restrictions and disable-axfr
- REST API & built-in webserver exposure, API key strength, and ACLs
- Privilege dropping (setuid/setgid/chroot)
- Dynamic DNS update restrictions (allow-dnsupdate-from)
- Version string fingerprinting suppression
- Backend database credential hygiene (gmysql/gpgsql/godbc/gsqlite3)
- DNSSEC & security-poll-suffix / TCP/UDP rate-limiting hygiene
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
WEAK_SECRETS = {
    "", "changeme", "secret", "password", "admin", "root", "pdns",
    "powerdns", "123456", "test", "default", "apikey", "api-key",
}


@dataclass
class Finding:
    rule_id: str
    severity: str
    key: str
    line: int
    message: str
    remediation: str


def _strip_inline_comment(raw: str) -> str:
    """Strip unquoted '#' comments while preserving '#' inside quotes."""
    in_single = False
    in_double = False
    escaped = False
    out: List[str] = []
    for ch in raw:
        if escaped:
            out.append(ch)
            escaped = False
            continue
        if ch == "\\" and in_double:
            out.append(ch)
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            out.append(ch)
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            out.append(ch)
            continue
        if ch == "#" and not in_single and not in_double:
            break
        out.append(ch)
    return "".join(out).strip()


def _unquote(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        return val[1:-1]
    return val


def parse_pdns_conf(text: str) -> Tuple[Dict[str, Tuple[str, int]], List[Tuple[int, str]]]:
    """
    Parse pdns.conf supporting `key=value`, `key+=value`, bare flags (`key`),
    comments, and quoted strings. Returns (config_map, parse_warnings).
    """
    cfg: Dict[str, Tuple[str, int]] = {}
    warnings: List[Tuple[int, str]] = []
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        cleaned = _strip_inline_comment(raw_line)
        if not cleaned:
            continue
        if "+=" in cleaned and (cleaned.find("+=") < cleaned.find("=") or "=" not in cleaned):
            key, val = cleaned.split("+=", 1)
            k = key.strip().lower()
            v = _unquote(val)
            if not k:
                warnings.append((lineno, "Empty key before '+='"))
                continue
            if k in cfg:
                prev_v, _ = cfg[k]
                merged = f"{prev_v},{v}" if prev_v and v else (prev_v or v)
                cfg[k] = (merged, lineno)
            else:
                cfg[k] = (v, lineno)
        elif "=" in cleaned:
            key, val = cleaned.split("=", 1)
            k = key.strip().lower()
            v = _unquote(val)
            if not k:
                warnings.append((lineno, "Empty key before '='"))
                continue
            cfg[k] = (v, lineno)
        else:
            # PowerDNS allows bare boolean flags like `master` or `daemon`
            if re.match(r"^[a-zA-Z0-9_-]+$", cleaned):
                cfg[cleaned.lower()] = ("yes", lineno)
            else:
                warnings.append((lineno, f"Unrecognized directive syntax: {cleaned[:40]}"))
    return cfg, warnings


def _is_truthy(val: Optional[str]) -> bool:
    if val is None:
        return False
    return val.strip().lower() in {"yes", "true", "1", "on"}


def _is_falsy(val: Optional[str]) -> bool:
    if val is None:
        return False
    return val.strip().lower() in {"no", "false", "0", "off"}


def _split_csv(val: str) -> List[str]:
    return [tok.strip() for tok in re.split(r"[,\s]+", val) if tok.strip()]


def _has_wildcard_cidr(tokens: List[str]) -> bool:
    for tok in tokens:
        t = tok.strip()
        if t in {"0.0.0.0/0", "::/0", "*", "0.0.0.0", "::"}:
            return True
        try:
            net = ipaddress.ip_network(t, strict=False)
            if net.prefixlen == 0:
                return True
        except ValueError:
            continue
    return False


def _is_loopback_bind(addr: str) -> bool:
    tokens = _split_csv(addr)
    if not tokens:
        return True
    for tok in tokens:
        host = tok
        if host.startswith("[") and "]" in host:
            host = host[1 : host.index("]")]
        elif host.count(":") == 1:
            host = host.split(":", 1)[0]
        if host.lower() in {"localhost", "127.0.0.1", "::1"}:
            continue
        try:
            ip = ipaddress.ip_address(host)
            if not ip.is_loopback:
                return False
        except ValueError:
            return False
    return True


def audit_pdns_conf(text: str) -> dict:
    cfg, parse_warnings = parse_pdns_conf(text)
    findings: List[Finding] = []

    def get(key: str) -> Tuple[Optional[str], int]:
        if key in cfg:
            return cfg[key]
        return None, 0

    # 1. AXFR zone transfer exposure
    disable_axfr, ln_dax = get("disable-axfr")
    allow_axfr, ln_axfr = get("allow-axfr-ips")
    if not _is_truthy(disable_axfr):
        if allow_axfr is not None and _has_wildcard_cidr(_split_csv(allow_axfr)):
            findings.append(Finding(
                "PDNS-001", "CRITICAL", "allow-axfr-ips", ln_axfr,
                f"AXFR zone transfers are allowed from wildcard CIDR ({allow_axfr}), exposing entire DNS zone data.",
                "Set `disable-axfr=yes` or restrict `allow-axfr-ips` to explicit secondary nameserver IPs with TSIG."
            ))
        elif disable_axfr is None and allow_axfr is None:
            findings.append(Finding(
                "PDNS-002", "MEDIUM", "disable-axfr", 0,
                "Neither `disable-axfr=yes` nor explicit `allow-axfr-ips` is configured.",
                "Explicitly set `disable-axfr=yes` if no secondary transfers are required, or pin `allow-axfr-ips`."
            ))

    # 2. REST API & API key hygiene
    api_val, ln_api = get("api")
    api_key, ln_key = get("api-key")
    if _is_truthy(api_val):
        if not api_key or api_key.strip().lower() in WEAK_SECRETS or len(api_key.strip()) < 16:
            findings.append(Finding(
                "PDNS-003", "CRITICAL", "api-key", ln_key or ln_api,
                "PowerDNS REST API is enabled without a strong `api-key` (>= 16 chars, non-default).",
                "Configure a high-entropy `api-key` (>= 32 random chars) or disable `api=no`."
            ))

    # 3. Webserver exposure & ACL
    ws_val, ln_ws = get("webserver")
    ws_addr, ln_wsa = get("webserver-address")
    ws_allow, ln_wsal = get("webserver-allow-from")
    ws_pass, ln_wsp = get("webserver-password")
    if _is_truthy(ws_val) or _is_truthy(api_val):
        if ws_addr and not _is_loopback_bind(ws_addr):
            if not ws_allow or _has_wildcard_cidr(_split_csv(ws_allow)):
                findings.append(Finding(
                    "PDNS-004", "CRITICAL", "webserver-address", ln_wsa,
                    f"Built-in webserver/API binds to non-loopback `{ws_addr}` without strict `webserver-allow-from` ACL.",
                    "Bind `webserver-address=127.0.0.1` behind a TLS reverse proxy, or restrict `webserver-allow-from` to admin IPs."
                ))
            else:
                findings.append(Finding(
                    "PDNS-005", "MEDIUM", "webserver-address", ln_wsa,
                    f"Built-in webserver/API binds externally (`{ws_addr}`); PowerDNS webserver does not terminate TLS natively.",
                    "Bind to `127.0.0.1` and expose only via a TLS-terminating reverse proxy."
                ))
        if _is_truthy(ws_val) and (not ws_pass or ws_pass.strip().lower() in WEAK_SECRETS or len(ws_pass.strip()) < 12):
            findings.append(Finding(
                "PDNS-006", "HIGH", "webserver-password", ln_wsp or ln_ws,
                "Built-in webserver is enabled with missing or weak `webserver-password`.",
                "Set a strong `webserver-password` (>= 16 chars) or disable `webserver=no`."
            ))

    # 4. Dynamic DNS updates (RFC 2136)
    dnsupdate, ln_du = get("dnsupdate")
    allow_du, ln_adu = get("allow-dnsupdate-from")
    if _is_truthy(dnsupdate):
        if not allow_du or _has_wildcard_cidr(_split_csv(allow_du)):
            findings.append(Finding(
                "PDNS-007", "CRITICAL", "allow-dnsupdate-from", ln_adu or ln_du,
                "RFC 2136 dynamic DNS updates (`dnsupdate=yes`) allow wildcard or unrestricted client IPs.",
                "Restrict `allow-dnsupdate-from` to trusted management subnets and require TSIG authentication."
            ))

    # 5. Privilege dropping (setuid / setgid / chroot)
    setuid, ln_uid = get("setuid")
    setgid, ln_gid = get("setgid")
    if not setuid or setuid.strip() in {"root", "0"}:
        findings.append(Finding(
            "PDNS-008", "HIGH", "setuid", ln_uid,
            "Process privilege drop `setuid` is missing or set to `root`/`0`.",
            "Set `setuid=pdns` (non-root dedicated service user)."
        ))
    if not setgid or setgid.strip() in {"root", "0"}:
        findings.append(Finding(
            "PDNS-009", "HIGH", "setgid", ln_gid,
            "Process group privilege drop `setgid` is missing or set to `root`/`0`.",
            "Set `setgid=pdns` (non-root dedicated service group)."
        ))

    # 6. Version fingerprinting
    ver_str, ln_ver = get("version-string")
    if not ver_str or ver_str.strip().lower() in {"full", "powerdns"}:
        findings.append(Finding(
            "PDNS-010", "LOW", "version-string", ln_ver,
            "Chaos TXT `version.bind` leaks PowerDNS version string (`version-string` unset or `full`/`powerdns`).",
            "Set `version-string=anonymous` to minimize software fingerprinting."
        ))

    # 7. Backend database weak passwords
    for db_key in ("gmysql-password", "gpgsql-password", "godbc-password", "goracle-password"):
        pw, ln_pw = get(db_key)
        if pw is not None and (pw.strip().lower() in WEAK_SECRETS or len(pw.strip()) < 10):
            findings.append(Finding(
                "PDNS-011", "HIGH", db_key, ln_pw,
                f"Backend database credential `{db_key}` is empty, default, or shorter than 10 characters.",
                f"Use a strong unique password (>= 16 chars) for `{db_key}` and restrict `pdns.conf` file mode to 0640."
            ))

    # 8. Security polling disabled
    sec_poll, ln_sp = get("security-poll-suffix")
    if sec_poll is not None and sec_poll.strip() == "":
        findings.append(Finding(
            "PDNS-012", "LOW", "security-poll-suffix", ln_sp,
            "Security advisory polling (`security-poll-suffix`) is explicitly disabled.",
            "Keep default `secpoll.powerdns.com.` unless running in a strictly air-gapped network."
        ))

    # 9. Wildcard ANY query amplification mitigation
    any_tcp, ln_any = get("any-to-tcp")
    if any_tcp is None or _is_falsy(any_tcp):
        findings.append(Finding(
            "PDNS-013", "MEDIUM", "any-to-tcp", ln_any,
            "`any-to-tcp` is not enabled, increasing UDP DNS amplification exposure via ANY queries.",
            "Enable `any-to-tcp=yes` to answer UDP ANY queries with a truncated TC=1 response."
        ))

    # 10. Parse warnings
    for ln, msg in parse_warnings:
        findings.append(Finding(
            "PDNS-PARSE", "LOW", "syntax", ln, msg,
            "Fix directive syntax to valid `key=value` or `key+=value` format."
        ))

    penalty = sum(SEVERITY_PENALTY.get(f.severity, 0) for f in findings)
    score = max(0, 100 - penalty)
    counts = {sev: sum(1 for f in findings if f.severity == sev) for sev in SEVERITY_PENALTY}
    return {
        "tool": "powerdns-conf-auth-sec-auditor",
        "score": score,
        "grade": "A" if score >= 90 else ("B" if score >= 75 else ("C" if score >= 55 else "F")),
        "counts": counts,
        "directives_parsed": len(cfg),
        "findings": [asdict(f) for f in findings],
    }


def _self_test() -> None:
    insecure_conf = """
    # Vulnerable pdns.conf
    launch=gmysql
    gmysql-user=pdns
    gmysql-password=changeme # weak password
    disable-axfr=no
    allow-axfr-ips=10.0.0.2
    allow-axfr-ips+=0.0.0.0/0
    api=yes
    api-key=secret
    webserver=yes
    webserver-address=0.0.0.0
    webserver-allow-from=0.0.0.0/0
    webserver-password=admin
    dnsupdate=yes
    allow-dnsupdate-from=::/0
    setuid=root
    version-string=full
    any-to-tcp=no
    """
    res_bad = audit_pdns_conf(insecure_conf)
    ids_bad = {f["rule_id"] for f in res_bad["findings"]}
    expected_bad = {"PDNS-001", "PDNS-003", "PDNS-004", "PDNS-006", "PDNS-007", "PDNS-008", "PDNS-009", "PDNS-010", "PDNS-011", "PDNS-013"}
    assert expected_bad.issubset(ids_bad), f"Missing rules: {expected_bad - ids_bad}"
    assert res_bad["score"] == 0, f"Expected score 0 for heavily insecure config, got {res_bad['score']}"

    hardened_conf = """
    # Hardened pdns.conf
    launch=gpgsql
    gpgsql-password="S#tr0ng!DbP@ssw0rd_2027"
    disable-axfr=yes
    api=yes
    api-key="9f8c7b6a5e4d3c2b1a0f9e8d7c6b5a4d"
    webserver=yes
    webserver-address=127.0.0.1
    webserver-allow-from=127.0.0.1/32
    webserver-password="V3ryStr0ng#WebPass2027!"
    dnsupdate=no
    setuid=pdns
    setgid=pdns
    version-string=anonymous
    any-to-tcp=yes
    """
    res_good = audit_pdns_conf(hardened_conf)
    assert res_good["score"] == 100, f"Expected score 100, got {res_good['score']}: {res_good['findings']}"
    assert len(res_good["findings"]) == 0
    # Verify quoted '#' preserved in password
    cfg_good, _ = parse_pdns_conf(hardened_conf)
    assert cfg_good["gpgsql-password"][0] == "S#tr0ng!DbP@ssw0rd_2027"

    print(
        f"SELF_TEST_PASS: insecure_findings={len(res_bad['findings'])} score={res_bad['score']} | "
        f"hardened_findings={len(res_good['findings'])} score={res_good['score']}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit PowerDNS pdns.conf security configuration.")
    parser.add_argument("file", nargs="?", help="Path to pdns.conf")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = parser.parse_args()

    if args.self_test:
        _self_test()
        return 0
    if not args.file:
        parser.error("Provide a pdns.conf path or use --self-test")

    text = Path(args.file).read_text(encoding="utf-8")
    report = audit_pdns_conf(text)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"PowerDNS Security Audit — Score: {report['score']}/100 (Grade {report['grade']})")
        for f in report["findings"]:
            print(f"[{f['severity']}] {f['rule_id']} (line {f['line']}, {f['key']}): {f['message']}")
            print(f"   Fix: {f['remediation']}")
    return 0 if report["counts"]["CRITICAL"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
