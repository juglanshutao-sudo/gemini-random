#!/usr/bin/env python3
"""Linux /etc/cups/cupsd.conf exposure & CVE-2024-47176 class security auditor."""
from __future__ import annotations
import argparse
import ipaddress
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Optional

@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str

def strip_inline_comment(line: str) -> str:
    s = line.strip()
    if not s or s.startswith("#"):
        return ""
    m = re.search(r"\s+#", s)
    return s[: m.start()].strip() if m else s

def is_non_loopback_listen(val: str) -> bool:
    v = val.strip().lower()
    if v.startswith("/"):  # UNIX domain socket
        return False
    host = v
    if v.startswith("["):
        end = v.find("]")
        host = v[1:end] if end != -1 else v
    elif ":" in v:
        host = v.rsplit(":", 1)[0]
    if host == "localhost":
        return False
    try:
        return not ipaddress.ip_address(host).is_loopback
    except ValueError:
        return True

def is_admin_location(path: str) -> bool:
    norm = re.sub(r"/+", "/", path.strip().lower()).rstrip("/")
    return norm == "/admin" or norm.startswith("/admin/")

def is_broad_allow(val: str) -> bool:
    v = re.sub(r"\s+", " ", val.strip().lower())
    if v.startswith("from "):
        v = v[5:].strip()
    return v in ("all", "@local", "*", "0.0.0.0/0", "::/0")

def audit_cupsd_text(text: str) -> List[Finding]:
    findings: List[Finding] = []
    network_exposed = False
    web_interface = False
    web_line = 0
    default_enc = None
    enc_line = 0

    in_loc: Optional[str] = None
    loc_start = 0
    loc_has_auth = False
    loc_has_require = False
    loc_allows_broad: List[tuple[int, str]] = []

    for ln, raw in enumerate(text.splitlines(), 1):
        line = strip_inline_comment(raw)
        if not line:
            continue
        m_open = re.match(r"^<(?:Location|LocationMatch)\s+([^>\s]+)\s*>$", line, re.IGNORECASE)
        if m_open:
            in_loc = m_open.group(1)
            loc_start = ln
            loc_has_auth = False
            loc_has_require = False
            loc_allows_broad = []
            continue
        if re.match(r"^</(?:Location|LocationMatch)\s*>$", line, re.IGNORECASE):
            if in_loc and is_admin_location(in_loc):
                for aln, aval in loc_allows_broad:
                    findings.append(Finding(
                        "CUPS-005", "CRITICAL", aln,
                        f"<Location {in_loc}> allows broad access ('Allow {aval}') to administrative endpoint"
                    ))
                if not loc_has_auth or not loc_has_require:
                    findings.append(Finding(
                        "CUPS-005", "HIGH", loc_start,
                        f"<Location {in_loc}> lacks explicit AuthType and Require directives"
                    ))
            in_loc = None
            continue

        parts = line.split(None, 1)
        key = parts[0].lower()
        val = parts[1].strip() if len(parts) > 1 else ""

        if in_loc is not None:
            if key == "authtype" and val.lower() != "none":
                loc_has_auth = True
            elif key == "require":
                loc_has_require = True
            elif key == "allow" and is_broad_allow(val):
                loc_allows_broad.append((ln, val))
            continue

        if key == "listen":
            if is_non_loopback_listen(val):
                network_exposed = True
                findings.append(Finding(
                    "CUPS-001", "CRITICAL", ln,
                    f"CUPS Listen '{val}' exposes IPP service beyond loopback/UNIX socket"
                ))
        elif key == "port":
            network_exposed = True
            findings.append(Finding(
                "CUPS-001", "CRITICAL", ln,
                f"CUPS Port '{val}' binds to all interfaces (0.0.0.0 / ::)"
            ))
        elif key == "browsing" and val.lower() in ("on", "yes", "true", "1"):
            findings.append(Finding(
                "CUPS-002", "HIGH", ln,
                f"Browsing '{val}' broadcasts printer spooler over network (disable unless required)"
            ))
        elif key == "browseallow" and val.lower() in ("all", "@local"):
            findings.append(Finding(
                "CUPS-002", "CRITICAL", ln,
                f"BrowseAllow '{val}' accepts remote printer discovery packets from untrusted hosts"
            ))
        elif key == "defaultauthtype" and val.lower() == "none":
            findings.append(Finding(
                "CUPS-003", "CRITICAL", ln,
                "DefaultAuthType None disables authentication globally"
            ))
        elif key == "webinterface" and val.lower() in ("yes", "on", "true", "1"):
            web_interface = True
            web_line = ln
        elif key == "defaultencryption":
            default_enc = val.lower()
            enc_line = ln

    if network_exposed and web_interface:
        findings.append(Finding(
            "CUPS-004", "HIGH", web_line,
            "WebInterface is enabled while CUPS listens on non-loopback network interfaces"
        ))
    if network_exposed and default_enc in ("never", "ifrequested"):
        findings.append(Finding(
            "CUPS-006", "MEDIUM", enc_line,
            f"DefaultEncryption '{default_enc}' allows cleartext credentials/jobs over network"
        ))
    return findings

def run_self_test() -> int:
    good = """
    Listen localhost
    Listen 127.0.0.2:631
    Listen [::1]:631
    Listen /run/cups/cups.sock
    Browsing Off # disabled
    DefaultAuthType Basic
    DefaultEncryption Required
    WebInterface No
    <Location /admin>
      Order allow,deny
      Allow localhost
      AuthType Default
      Require user @SYSTEM
    </Location>
    """
    assert audit_cupsd_text(good) == [], f"Expected 0 findings, got {audit_cupsd_text(good)}"

    # Adversarial inline comments + /admin/ trailing slash + Allow from @LOCAL
    bad = """
    Listen *:631 # exposed
    Browsing On # mDNS broadcast
    BrowseAllow all # any host
    DefaultAuthType None # disabled
    WebInterface Yes # temp
    DefaultEncryption Never # legacy
    <Location /admin/>
      Allow from @LOCAL # LAN access
    </Location>
    """
    f_bad = audit_cupsd_text(bad)
    ids = {f.rule_id for f in f_bad}
    assert {"CUPS-001", "CUPS-002", "CUPS-003", "CUPS-004", "CUPS-005", "CUPS-006"}.issubset(ids), f"Missing rules: {ids}"

    port_cfg = "Port 631\nWebInterface On\n"
    f_port = audit_cupsd_text(port_cfg)
    assert any(f.rule_id == "CUPS-001" for f in f_port) and any(f.rule_id == "CUPS-004" for f in f_port)

    print("SELF-TEST PASSED: 3/3 cupsd.conf security audit scenarios (incl. inline comments & /admin/ normalization) verified.")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser(description="Linux /etc/cups/cupsd.conf security auditor")
    ap.add_argument("file", nargs="?", help="Path to cupsd.conf")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.file:
        ap.error("Provide a cupsd.conf file or --self-test")
    findings = audit_cupsd_text(Path(args.file).read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
        if not findings:
            print("PASS: 0 findings.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
