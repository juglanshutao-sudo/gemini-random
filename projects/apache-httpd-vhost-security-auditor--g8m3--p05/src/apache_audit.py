"""Offline Apache HTTP Server (httpd.conf / VirtualHost / .htaccess) security auditor."""
from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from dataclasses import asdict, dataclass


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    scope: str
    message: str


def _parse_tokens(line: str) -> list[str]:
    try:
        return shlex.split(line, comments=True)
    except ValueError:
        return line.split("#", 1)[0].split()


def audit_apache_config(text: str, filename: str = "httpd.conf") -> dict:
    findings: list[Finding] = []
    scope_stack: list[tuple[str, int]] = []
    vhosts: list[dict] = []
    current_vhost: dict | None = None

    has_server_tokens_prod = False
    has_server_sig_off = False
    has_trace_off = False

    lines = text.splitlines()
    for lineno, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue

        # Block close
        m_close = re.match(r"^</\s*([A-Za-z0-9_]+)\s*>", stripped)
        if m_close:
            tag = m_close.group(1).lower()
            if scope_stack and scope_stack[-1][0].split()[0].lower() == tag:
                scope_stack.pop()
            if tag == "virtualhost" and current_vhost is not None:
                vhosts.append(current_vhost)
                current_vhost = None
            continue

        # Block open
        m_open = re.match(r"^<\s*([A-Za-z0-9_]+)(?:\s+([^>]+))?\s*>", stripped)
        if m_open:
            tag = m_open.group(1)
            arg = (m_open.group(2) or "").strip()
            scope_label = f"{tag} {arg}".strip()
            scope_stack.append((scope_label, lineno))
            if tag.lower() == "virtualhost":
                current_vhost = {
                    "line": lineno,
                    "arg": arg,
                    "server_name": None,
                    "ssl_on": False,
                    "has_hsts": False,
                    "has_ssl_proto": False,
                    "ssl_ca": None,
                    "has_proxy": False,
                    "has_modsec_in_loc": False,
                }
            continue

        tokens = _parse_tokens(stripped)
        if not tokens:
            continue
        directive = tokens[0].lower()
        args = tokens[1:]
        scope = " > ".join(s for s, _ in scope_stack) if scope_stack else "global"

        if directive == "servertokens":
            val = args[0].lower() if args else ""
            if val in ("prod", "productonly"):
                has_server_tokens_prod = True
            else:
                findings.append(Finding("APD001", "MEDIUM", lineno, scope, f"ServerTokens is '{val}'; set 'ServerTokens Prod' to hide OS/version."))
        elif directive == "serversignature":
            val = args[0].lower() if args else ""
            if val == "off":
                has_server_sig_off = True
            else:
                findings.append(Finding("APD002", "LOW", lineno, scope, f"ServerSignature is '{val}'; set 'ServerSignature Off'."))
        elif directive == "traceenable":
            val = args[0].lower() if args else ""
            if val == "off":
                has_trace_off = True
            else:
                findings.append(Finding("APD003", "MEDIUM", lineno, scope, "TraceEnable is not Off (exposes Cross-Site Tracing)."))
        elif directive == "options":
            for opt in args:
                ol = opt.lower()
                if ol in ("indexes", "+indexes"):
                    findings.append(Finding("APD004", "HIGH", lineno, scope, "Options enables directory listing ('Indexes'); disable with '-Indexes'."))
                if ol in ("execcgi", "+execcgi"):
                    findings.append(Finding("APD005", "MEDIUM", lineno, scope, "Options enables ExecCGI; avoid unless strictly required."))
        elif directive == "allowoverride":
            if any(a.lower() == "all" for a in args):
                findings.append(Finding("APD006", "HIGH", lineno, scope, "AllowOverride All delegates runtime config (.htaccess) including SetHandler risks."))
        elif directive == "proxyrequests":
            if args and args[0].lower() == "on":
                findings.append(Finding("APD007", "CRITICAL", lineno, scope, "ProxyRequests On creates an open forward proxy; disable for reverse proxies."))
        elif directive == "sslengine":
            if current_vhost is not None and args and args[0].lower() == "on":
                current_vhost["ssl_on"] = True
        elif directive == "sslprotocol":
            if current_vhost is not None:
                current_vhost["has_ssl_proto"] = True
            toks = [a.lower() for a in args]
            weak = []
            for t in toks:
                if t in ("sslv2", "+sslv2", "sslv3", "+sslv3", "tlsv1", "+tlsv1", "tlsv1.0", "+tlsv1.0", "tlsv1.1", "+tlsv1.1"):
                    weak.append(t)
            if any(t in ("all", "+all") for t in toks):
                if "-sslv3" not in toks or "-tlsv1" not in toks or "-tlsv1.1" not in toks:
                    weak.append("all-without-weak-negation")
            if weak:
                findings.append(Finding("APD008", "HIGH", lineno, scope, f"Weak SSLProtocol configuration ({', '.join(weak)}); require TLSv1.2+ / TLSv1.3."))
        elif directive == "sslciphersuite":
            joined = " ".join(args).upper()
            for bad in ("RC4", "3DES", "DES-CBC", "NULL", "EXPORT", "MD5"):
                if bad in joined and f"!{bad}" not in joined:
                    findings.append(Finding("APD009", "HIGH", lineno, scope, f"Weak cipher '{bad}' allowed in SSLCipherSuite."))
        elif directive == "header":
            joined = " ".join(args).lower()
            if "strict-transport-security" in joined and current_vhost is not None:
                current_vhost["has_hsts"] = True
        elif directive == "servername" and current_vhost is not None and args:
            current_vhost["server_name"] = args[0].lower()
        elif directive == "sslcacertificatefile" and current_vhost is not None and args:
            current_vhost["ssl_ca"] = args[0]
        elif directive == "proxypass" and current_vhost is not None:
            current_vhost["has_proxy"] = True
        elif directive == "require":
            if len(args) >= 2 and args[0].lower() == "all" and args[1].lower() == "granted":
                if any(s.lower().startswith("directory /") and s.strip().lower() in ("directory /", 'directory "/"') for s, _ in scope_stack):
                    findings.append(Finding("APD010", "CRITICAL", lineno, scope, "Root <Directory /> uses 'Require all granted'; must be 'Require all denied'."))
        elif directive == "secrequestbodylimit":
            if any(s.lower().startswith("locationmatch") for s, _ in scope_stack):
                findings.append(Finding("APD011", "MEDIUM", lineno, scope, "SecRequestBodyLimit inside <LocationMatch> can be ignored (ModSecurity#2873); set at <VirtualHost> scope."))

    # Global baseline checks
    if not has_server_tokens_prod and ".htaccess" not in filename:
        findings.append(Finding("APD001", "MEDIUM", 1, "global", "Missing 'ServerTokens Prod' directive (Apache defaults to exposing OS/modules)."))
    if not has_server_sig_off and ".htaccess" not in filename:
        findings.append(Finding("APD002", "LOW", 1, "global", "Missing 'ServerSignature Off' directive."))
    if not has_trace_off and ".htaccess" not in filename:
        findings.append(Finding("APD003", "MEDIUM", 1, "global", "Missing 'TraceEnable Off' directive."))

    # VirtualHost cross-checks (Certbot#10524, #9695, CVE-2025-23048 TLS CA mismatch)
    port_names: dict[tuple[str, str], int] = {}
    ssl_cas = set()
    for vh in vhosts:
        if vh["ssl_on"] and not vh["has_hsts"]:
            findings.append(Finding("APD012", "MEDIUM", vh["line"], f"VirtualHost {vh['arg']}", "TLS VirtualHost missing Strict-Transport-Security (HSTS) header."))
        if vh["ssl_on"] and not vh["has_ssl_proto"]:
            findings.append(Finding("APD008", "HIGH", vh["line"], f"VirtualHost {vh['arg']}", "TLS VirtualHost missing explicit SSLProtocol hardening."))
        if vh["ssl_ca"]:
            ssl_cas.add(vh["ssl_ca"])
        if vh["server_name"]:
            key = (vh["arg"], vh["server_name"])
            if key in port_names:
                findings.append(Finding("APD013", "HIGH", vh["line"], f"VirtualHost {vh['arg']}", f"Duplicate VirtualHost ({vh['arg']} / {vh['server_name']}) collides with line {port_names[key]} (Certbot#10524)."))
            port_names[key] = vh["line"]

    if len(ssl_cas) > 1:
        findings.append(Finding("APD014", "HIGH", 1, "global", "Multiple VirtualHosts use differing SSLCACertificateFile values; verify TLS 1.3 session resumption isolation (CVE-2025-23048)."))

    return {
        "file": filename,
        "vhosts_analyzed": len(vhosts),
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Apache HTTPD / VirtualHost Security Auditor")
    ap.add_argument("config", help="Path to httpd.conf / vhost.conf / .htaccess")
    ap.add_argument("--json", action="store_true", help="Output JSON report")
    args = ap.parse_args(argv)
    with open(args.config, encoding="utf-8") as f:
        res = audit_apache_config(f.read(), filename=args.config)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Apache Audit: {res['file']} ({res['vhosts_analyzed']} vhosts, {res['finding_count']} findings)")
        for item in res["findings"]:
            print(f"  [{item['severity']:8s}] {item['rule_id']} L{item['line']} ({item['scope']}): {item['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
