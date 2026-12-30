#!/usr/bin/env python3
"""Linux rsyslog.conf Log Forwarding & Storage Security Auditor (Batch 27 P05, V3)."""
import argparse, json, re, sys
from dataclasses import dataclass, asdict
from typing import List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    message: str
    remediation: str


def strip_comment(line: str) -> str:
    """Strip inline # comments outside single/double quotes."""
    in_sq = False
    in_dq = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        elif ch == "#" and not in_sq and not in_dq:
            return line[:i].strip()
    return line.strip()


def audit_rsyslog(text: str) -> List[Finding]:
    findings: List[Finding] = []
    active_lines: List[Tuple[int, str]] = []
    for ln, raw in enumerate(text.splitlines(), 1):
        s = strip_comment(raw)
        if s:
            active_lines.append((ln, s))

    active_text = "\n".join(s for _, s in active_lines)
    has_tls_driver = bool(re.search(
        r"(?:\$DefaultNetstreamDriver\s+(?:gtls|ossl)\b|StreamDriver\s*=\s*['\"](?:gtls|ossl)['\"])",
        active_text, re.I
    ))
    has_tls_mode = bool(re.search(
        r"(?:\$ActionSendStreamDriverMode\s+1\b|StreamDriverMode\s*=\s*['\"]?1['\"]?)",
        active_text, re.I
    ))
    has_allowed_sender = bool(re.search(r"\$AllowedSender\b", active_text, re.I))
    has_imudp_or_imtcp = False
    im_line = 0

    # Collect multi-line RainerScript action(...) blocks
    action_blocks: List[Tuple[int, str]] = []
    in_action = False
    action_start = 0
    action_buf: List[str] = []
    paren_depth = 0

    for ln, s in active_lines:
        if not in_action and re.search(r"\baction\s*\(", s, re.I):
            in_action = True
            action_start = ln
            action_buf = [s]
            paren_depth = s.count("(") - s.count(")")
            if paren_depth <= 0:
                action_blocks.append((action_start, " ".join(action_buf)))
                in_action = False
        elif in_action:
            action_buf.append(s)
            paren_depth += s.count("(") - s.count(")")
            if paren_depth <= 0:
                action_blocks.append((action_start, " ".join(action_buf)))
                in_action = False

        # Legacy unencrypted forwarding: *.* @host or *.* @@host
        m_fwd = re.search(r"(^|\s)(@@?)([a-zA-Z0-9._\[\]:-]+)", s)
        if m_fwd and not s.startswith("$") and not s.startswith("module") and not s.startswith("input"):
            proto = m_fwd.group(2)
            host = m_fwd.group(3)
            if proto == "@":
                findings.append(Finding(
                    "RSYS-001", "HIGH", ln,
                    f"Unencrypted UDP remote syslog forwarding to {host} (@{host}).",
                    "Use omfwd over TCP with TLS (StreamDriver=\"gtls\" or \"ossl\", StreamDriverMode=\"1\")."
                ))
            elif proto == "@@" and not (has_tls_driver and has_tls_mode):
                findings.append(Finding(
                    "RSYS-002", "HIGH", ln,
                    f"Plaintext TCP remote syslog forwarding to {host} without active TLS driver/mode.",
                    "Enable gtls/ossl stream driver with $ActionSendStreamDriverMode 1 and x509/name auth."
                ))

        # Anonymous TLS auth mode
        if re.search(r"(StreamDriverAuthMode|ActionSendStreamDriverAuthMode)\s*=?\s*[\"']?anon[\"']?", s, re.I):
            findings.append(Finding(
                "RSYS-003", "CRITICAL", ln,
                "TLS stream driver uses anonymous authentication (anon), vulnerable to MITM.",
                "Use x509/name or x509/certvalid with StreamDriverPermittedPeers."
            ))

        # Insecure file creation mode
        m_mode = re.search(r"\$FileCreateMode\s+0?([0-7]{3,4})", s, re.I)
        if m_mode:
            mode_val = int(m_mode.group(1), 8)
            if (mode_val & 0o007) != 0 or (mode_val & 0o020) != 0:
                findings.append(Finding(
                    "RSYS-004", "MEDIUM", ln,
                    f"Permissive $FileCreateMode {m_mode.group(1)} allows world/group-write log access.",
                    "Set $FileCreateMode 0640 (or 0600) and $DirCreateMode 0750."
                ))

        # Unencrypted network listeners
        if re.search(r"(imudp|imtcp|\$UDPServerRun|\$InputTCPServerRun)", s, re.I):
            has_imudp_or_imtcp = True
            if im_line == 0:
                im_line = ln

        # Running as root without privilege drop
        if re.search(r"\$PrivDropToUser\s+root\b", s, re.I):
            findings.append(Finding(
                "RSYS-006", "MEDIUM", ln,
                "$PrivDropToUser set to root; rsyslog retains full root privileges.",
                "Drop privileges to a dedicated non-root user such as syslog."
            ))

    # Inspect collected RainerScript action(...) blocks (single or multi-line)
    for ln, blk in action_blocks:
        if re.search(r'type\s*=\s*["\']omfwd["\']', blk, re.I):
            has_blk_mode = bool(re.search(r'StreamDriverMode\s*=\s*["\']?1["\']?', blk, re.I))
            has_blk_drv = bool(re.search(r'StreamDriver\s*=\s*["\'](?:gtls|ossl)["\']', blk, re.I)) or has_tls_driver
            if not (has_blk_mode and has_blk_drv):
                findings.append(Finding(
                    "RSYS-002", "HIGH", ln,
                    "omfwd action configured without complete TLS (requires StreamDriver=\"gtls\"|\"ossl\" and StreamDriverMode=\"1\").",
                    "Set StreamDriver=\"gtls\" (or \"ossl\"), StreamDriverMode=\"1\", StreamDriverAuthMode=\"x509/name\"."
                ))

    if has_imudp_or_imtcp and not has_allowed_sender and not has_tls_driver:
        findings.append(Finding(
            "RSYS-005", "HIGH", im_line,
            "Network syslog listener (imudp/imtcp) enabled without $AllowedSender or TLS.",
            "Restrict sources via $AllowedSender or migrate to imtcp with mutual TLS."
        ))
    return findings


def run_self_test() -> int:
    bad = """
# $DefaultNetstreamDriver gtls
# $AllowedSender TCP, 10.0.0.0/8
module(load="imudp")
$FileCreateMode 0644
$ActionSendStreamDriverAuthMode anon
$PrivDropToUser root
*.* @10.0.0.5:514
*.* @@logs.example.com:514
"""
    good = """
$DefaultNetstreamDriver gtls
$ActionSendStreamDriverMode 1
$ActionSendStreamDriverAuthMode x509/name
$FileCreateMode 0640
$PrivDropToUser syslog
*.* @@logs.example.com:6514
action(
    type="omfwd"
    Target="siem.example.com"
    Port="6514"
    Protocol="tcp"
    StreamDriver="gtls"
    StreamDriverMode="1"
    StreamDriverAuthMode="x509/name"
)
"""
    fb = audit_rsyslog(bad)
    fg = audit_rsyslog(good)
    ids = {f.rule_id for f in fb}
    assert {"RSYS-001", "RSYS-002", "RSYS-003", "RSYS-004", "RSYS-005", "RSYS-006"}.issubset(ids), f"Missing: {ids}"
    assert len(fg) == 0, f"False positives on hardened rsyslog: {fg}"
    print(f"[PASS] rsyslog_auditor self-test passed ({len(fb)} findings on bad, 0 on hardened + multiline omfwd + comment isolation).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="rsyslog.conf Security Auditor")
    ap.add_argument("path", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.path:
        ap.error("Provide a rsyslog.conf path or --self-test")
    with open(args.path, "r", encoding="utf-8") as fh:
        findings = audit_rsyslog(fh.read())
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}): {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
