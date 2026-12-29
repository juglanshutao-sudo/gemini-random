"""Offline Apache HTTP Server (httpd.conf / VirtualHost / .htaccess) security auditor (V2)."""
from __future__ import annotations

import argparse
import json
import re
import shlex
from dataclasses import asdict, dataclass


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    scope: str
    message: str


def _logical_lines(text: str) -> list[tuple[int, str]]:
    """Join trailing backslash line continuations while preserving logical start line numbers."""
    out: list[tuple[int, str]] = []
    buf = ""
    start_ln = 1
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if not buf:
            start_ln = lineno
        if raw.rstrip().endswith("\\") and not raw.rstrip().endswith("\\\\"):
            buf += raw.rstrip()[:-1] + " "
        else:
            out.append((start_ln, buf + raw))
            buf = ""
    if buf:
        out.append((start_ln, buf))
    return out


def _parse_tokens(line: str) -> list[str]:
    try:
        return shlex.split(line, comments=True)
    except ValueError:
        return line.split("#", 1)[0].split()


WEAK_CIPHER_RE = re.compile(r"^(?:RC4|3DES|DES-CBC|NULL|ANULL|ENULL|EXPORT|MD5)(?:$|[-_])", re.IGNORECASE)


def _find_weak_ciphers(cipher_str: str) -> list[str]:
    """Evaluate OpenSSL ':'-separated cipher terms respecting '!' permanent exclusion and '-' removal."""
    permanently_banned: set[str] = set()
    allowed_weak: set[str] = set()
    for raw_term in re.split(r"[:,\s]+", cipher_str):
        term = raw_term.strip()
        if not term:
            continue
        prefix = term[0] if term[0] in ("!", "-", "+") else ""
        core = term[1:] if prefix else term
        cu = core.upper()
        if not WEAK_CIPHER_RE.match(cu):
            continue
        if prefix == "!":
            permanently_banned.add(cu)
            allowed_weak.discard(cu)
        elif prefix == "-":
            allowed_weak.discard(cu)
        else:
            if cu not in permanently_banned:
                allowed_weak.add(cu)
    return sorted(allowed_weak)


def audit_apache_config(text: str, filename: str = "httpd.conf") -> dict:
    findings: list[Finding] = []
    scope_stack: list[tuple[str, int]] = []
    vhosts: list[dict] = []
    current_vhost: dict | None = None

    has_server_tokens_prod = False
    has_server_sig_off = False
    has_trace_off = False

    for lineno, raw in _logical_lines(text):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue

        m_close = re.match(r"^</\s*([A-Za-z0-9_]+)\s*>", stripped)
        if m_close:
            tag = m_close.group(1).lower()
            if scope_stack and scope_stack[-1][0].split()[0].lower() == tag:
                scope_stack.pop()
            if tag == "virtualhost" and current_vhost is not None:
                vhosts.append(current_vhost)
                current_vhost = None
            continue

        m_open = re.match(r"^<\s*([A-Za-z0-9_]+)(?:\s+([^>]+))?\s*>", stripped)
        if m_open:
            tag = m_open.group(1)
            arg = (m_open.group(2) or "").strip()
            scope_stack.append((f"{tag} {arg}".strip(), lineno))
            if tag.lower() == "virtualhost":
                current_vhost = {
                    "line": lineno, "arg": arg, "server_name": None,
                    "ssl_on": False, "has_hsts": False, "has_ssl_proto": False, "ssl_ca": None,
                }
            continue

        tokens = _parse_tokens(stripped)
        if not tokens:
            continue
        directive = tokens[0].lower()
        args = tokens[1:]
        scope = " > ".join(s for s, _ in scope_stack) if scope_stack else "global"
        in_global = len(scope_stack) == 0

        if directive == "servertokens":
            val = args[0].lower() if args else ""
            if val in ("prod", "productonly"):
                if in_global:
                    has_server_tokens_prod = True
            else:
                findings.append(Finding("APD001", "MEDIUM", lineno, scope, f"ServerTokens is '{val}'; set 'ServerTokens Prod'."))
        elif directive == "serversignature":
            val = args[0].lower() if args else ""
            if val == "off":
                if in_global:
                    has_server_sig_off = True
            else:
                findings.append(Finding("APD002", "LOW", lineno, scope, f"ServerSignature is '{val}'; set 'ServerSignature Off'."))
        elif directive == "traceenable":
            val = args[0].lower() if args else ""
            if val == "off":
                if in_global:
                    has_trace_off = True
            else:
                findings.append(Finding("APD003", "MEDIUM", lineno, scope, "TraceEnable is not Off (Cross-Site Tracing)."))
        elif directive == "options":
            for opt in args:
                ol = opt.lower()
                if ol in ("indexes", "+indexes"):
                    findings.append(Finding("APD004", "HIGH", lineno, scope, "Options enables directory listing ('Indexes')."))
                if ol in ("execcgi", "+execcgi"):
                    findings.append(Finding("APD005", "MEDIUM", lineno, scope, "Options enables ExecCGI."))
        elif directive == "allowoverride":
            if any(a.lower() == "all" for a in args):
                findings.append(Finding("APD006", "HIGH", lineno, scope, "AllowOverride All delegates runtime config (.htaccess)."))
        elif directive == "proxyrequests":
            if args and args[0].lower() == "on":
                findings.append(Finding("APD007", "CRITICAL", lineno, scope, "ProxyRequests On creates an open forward proxy."))
        elif directive == "sslengine":
            if current_vhost is not None and args and args[0].lower() == "on":
                current_vhost["ssl_on"] = True
        elif directive == "sslprotocol":
            if current_vhost is not None:
                current_vhost["has_ssl_proto"] = True
            toks = [a.lower() for a in args]
            weak = [t for t in toks if t in ("sslv2", "+sslv2", "sslv3", "+sslv3", "tlsv1", "+tlsv1", "tlsv1.0", "+tlsv1.0", "tlsv1.1", "+tlsv1.1")]
            if any(t in ("all", "+all") for t in toks):
                if "-sslv3" not in toks or "-tlsv1" not in toks or "-tlsv1.1" not in toks:
                    weak.append("all-without-weak-negation")
            if weak:
                findings.append(Finding("APD008", "HIGH", lineno, scope, f"Weak SSLProtocol ({', '.join(weak)}); require TLSv1.2+ / TLSv1.3."))
        elif directive == "sslciphersuite":
            for bad in _find_weak_ciphers(" ".join(args)):
                findings.append(Finding("APD009", "HIGH", lineno, scope, f"Weak cipher '{bad}' allowed in SSLCipherSuite."))
        elif directive == "header":
            low = [a.lower() for a in args]
            # Require set/add/merge action (not unset/edit/note)
            if current_vhost is not None and "strict-transport-security" in low:
                action_tokens = [t for t in low if t in ("set", "setifempty", "add", "merge", "unset")]
                if action_tokens and action_tokens[0] != "unset":
                    current_vhost["has_hsts"] = True
        elif directive == "servername" and current_vhost is not None and args:
            current_vhost["server_name"] = args[0].lower()
        elif directive == "sslcacertificatefile" and current_vhost is not None and args:
            current_vhost["ssl_ca"] = args[0]
        elif directive == "require":
            if len(args) >= 2 and args[0].lower() == "all" and args[1].lower() == "granted":
                if any(s.strip().lower() in ("directory /", 'directory "/"') for s, _ in scope_stack):
                    findings.append(Finding("APD010", "CRITICAL", lineno, scope, "Root <Directory /> uses 'Require all granted'."))
        elif directive == "secrequestbodylimit":
            if any(s.lower().startswith("locationmatch") for s, _ in scope_stack):
                findings.append(Finding("APD011", "MEDIUM", lineno, scope, "SecRequestBodyLimit inside <LocationMatch> can be ignored (ModSecurity#2873)."))

    if not has_server_tokens_prod and ".htaccess" not in filename:
        findings.append(Finding("APD001", "MEDIUM", 1, "global", "Missing global 'ServerTokens Prod' directive."))
    if not has_server_sig_off and ".htaccess" not in filename:
        findings.append(Finding("APD002", "LOW", 1, "global", "Missing global 'ServerSignature Off' directive."))
    if not has_trace_off and ".htaccess" not in filename:
        findings.append(Finding("APD003", "MEDIUM", 1, "global", "Missing global 'TraceEnable Off' directive."))

    port_names: dict[tuple[str, str], int] = {}
    ssl_cas = set()
    for vh in vhosts:
        if vh["ssl_on"] and not vh["has_hsts"]:
            findings.append(Finding("APD012", "MEDIUM", vh["line"], f"VirtualHost {vh['arg']}", "TLS VirtualHost missing HSTS header."))
        if vh["ssl_on"] and not vh["has_ssl_proto"]:
            findings.append(Finding("APD008", "HIGH", vh["line"], f"VirtualHost {vh['arg']}", "TLS VirtualHost missing SSLProtocol hardening."))
        if vh["ssl_ca"]:
            ssl_cas.add(vh["ssl_ca"])
        if vh["server_name"]:
            key = (vh["arg"], vh["server_name"])
            if key in port_names:
                findings.append(Finding("APD013", "HIGH", vh["line"], f"VirtualHost {vh['arg']}", f"Duplicate VirtualHost ({vh['arg']} / {vh['server_name']}) collides with line {port_names[key]}."))
            port_names[key] = vh["line"]

    if len(ssl_cas) > 1:
        findings.append(Finding("APD014", "HIGH", 1, "global", "Multiple VirtualHosts use differing SSLCACertificateFile values (CVE-2025-23048)."))

    return {"file": filename, "vhosts_analyzed": len(vhosts), "finding_count": len(findings), "findings": [asdict(f) for f in findings]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Apache HTTPD / VirtualHost Security Auditor")
    ap.add_argument("config")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        with open(args.config, encoding="utf-8") as f:
            res = audit_apache_config(f.read(), filename=args.config)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Error reading {args.config}: {exc}")
        return 2
    print(json.dumps(res, indent=2) if args.json else f"Apache Audit: {res['finding_count']} findings")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
