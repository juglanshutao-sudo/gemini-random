#!/usr/bin/env python3
"""Offline CIS Linux Security Auditor for /etc/systemd/journald.conf (Batch 29 P05)."""
import argparse, json, re, sys
from pathlib import Path

TRUE_VALS = {"yes", "true", "1", "on", "y", "t"}
FALSE_VALS = {"no", "false", "0", "off", "n", "f"}

def audit_journald(text: str):
    findings = []
    in_journal = False
    cfg = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        # systemd.syntax(7): comments only at start of line
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            in_journal = (line.lower() == "[journal]")
            continue
        if not in_journal:
            continue
        if "=" not in line:
            findings.append({"line": lineno, "severity": "LOW", "rule": "SYNTAX", "msg": f"Malformed line: {line}"})
            continue
        k, v = [x.strip() for x in line.split("=", 1)]
        cfg[k.lower()] = (v.lower(), lineno)

    storage, sl = cfg.get("storage", ("auto", 0))
    if storage in ("volatile", "none"):
        findings.append({"line": sl, "severity": "CRITICAL", "rule": "VOLATILE_STORAGE",
                         "msg": f"Storage={storage} discards logs across reboots; set Storage=persistent (CIS 4.2.2.3)."})
    elif storage != "persistent":
        findings.append({"line": sl, "severity": "MEDIUM", "rule": "STORAGE_NOT_EXPLICIT",
                         "msg": f"Storage={storage} is not explicitly persistent; set Storage=persistent."})

    compress, cl = cfg.get("compress", ("yes", 0))
    if compress in FALSE_VALS:
        findings.append({"line": cl, "severity": "MEDIUM", "rule": "COMPRESS_DISABLED",
                         "msg": "Compress is disabled, accelerating log rotation/loss (CIS 4.2.2.2)."})

    seal, sel = cfg.get("seal", ("no", 0))
    if seal not in TRUE_VALS:
        findings.append({"line": sel, "severity": "HIGH", "rule": "FSS_SEAL_DISABLED",
                         "msg": "Forward Secure Sealing (Seal=yes) is not enabled to detect post-compromise log tampering."})

    fts, fl = cfg.get("forwardtosyslog", ("no", 0))
    if fts not in TRUE_VALS:
        findings.append({"line": fl, "severity": "MEDIUM", "rule": "NO_SYSLOG_FORWARD",
                         "msg": "ForwardToSyslog is not enabled for centralized SIEM forwarding (CIS 4.2.2.1)."})

    rlb, rl = cfg.get("ratelimitburst", ("10000", 0))
    if re.fullmatch(r"0+", rlb):
        findings.append({"line": rl, "severity": "HIGH", "rule": "RATELIMIT_DISABLED",
                         "msg": f"RateLimitBurst={rlb} disables flood protection, enabling disk exhaustion DoS."})

    rli, rll = cfg.get("ratelimitintervalsec", ("30s", 0))
    if re.fullmatch(r"0+(?:s|ms|us|min|h)?", rli):
        findings.append({"line": rll, "severity": "HIGH", "rule": "RATELIMIT_INTERVAL_DISABLED",
                         "msg": f"RateLimitIntervalSec={rli} disables journald rate limiting."})

    smu, smul = cfg.get("systemmaxuse", ("", 0))
    if not smu or re.fullmatch(r"0+[a-z]*", smu):
        findings.append({"line": smul, "severity": "LOW", "rule": "NO_DISK_CAP",
                         "msg": "SystemMaxUse is unset or zero; configure an explicit disk quota."})

    return findings

def self_test():
    bad = """
[Journal]
Storage=volatile
Compress=off
Seal=n
ForwardToSyslog=false
RateLimitBurst=00
RateLimitIntervalSec=0s
SystemMaxUse=
"""
    good = """
[Journal]
Storage=persistent
Compress=yes
Seal=on
ForwardToSyslog=true
RateLimitBurst=5000
RateLimitIntervalSec=30s
SystemMaxUse=2G
"""
    fb = audit_journald(bad)
    fg = audit_journald(good)
    assert len(fb) == 7, f"Expected 7 findings on bad config, got {fb}"
    assert len(fg) == 0, f"Expected 0 findings on hardened config, got {fg}"
    # Inline # comment must not be stripped into valid persistent
    f_inline = audit_journald("[Journal]\nStorage=persistent # comment\nSeal=yes\nForwardToSyslog=yes\nSystemMaxUse=1G\n")
    assert any(x["rule"] == "STORAGE_NOT_EXPLICIT" for x in f_inline), f"Inline comment bypass not caught: {f_inline}"
    print(f"[PASS] journald_auditor self-test passed ({len(fb)} findings on bad, 0 on hardened + systemd.syntax checks).")

def main():
    ap = argparse.ArgumentParser(description="Audit /etc/systemd/journald.conf for CIS logging & FSS security.")
    ap.add_argument("file", nargs="?", help="Path to journald.conf")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    text = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
    print(json.dumps(audit_journald(text), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
