#!/usr/bin/env python3
"""Offline CIS Security Auditor for /etc/security/limits.conf & coredump.conf (Batch 29 P06)."""
import argparse, json, re, sys
from pathlib import Path

UNLIMITED_VALS = {"unlimited", "infinity", "-1"}

def audit_limits_and_coredump(text: str):
    findings = []
    # Track last-wins effective global wildcard rules
    global_hard_core = None
    global_nproc_finite = False
    has_coredump_section = False
    in_coredump = False
    coredump_cfg = {}

    for lineno, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(";"):
            continue
        if s.startswith("[") and s.endswith("]"):
            in_coredump = (s.lower() == "[coredump]")
            if in_coredump:
                has_coredump_section = True
            continue
        if in_coredump:
            if "=" in s:
                k, v = [x.strip().lower() for x in s.split("=", 1)]
                coredump_cfg[k] = (v, lineno)
            continue

        # limits.conf line (strip leading-space inline comment if any)
        parts = re.sub(r"\s+#.*$", "", s).split()
        if len(parts) == 4:
            dom, ltype, item, val = parts[0], parts[1].lower(), parts[2].lower(), parts[3].lower()
            is_unlim = val in UNLIMITED_VALS
            if item == "core":
                if is_unlim:
                    findings.append({"line": lineno, "severity": "CRITICAL", "rule": "UNLIMITED_COREDUMP",
                                     "msg": f"Domain '{dom}' allows unlimited core dumps ({val}), leaking RAM secrets."})
                elif val != "0":
                    findings.append({"line": lineno, "severity": "HIGH", "rule": "NONZERO_COREDUMP",
                                     "msg": f"Domain '{dom}' sets non-zero core dump size ({val})."})
                if dom == "*" and ltype in ("hard", "-"):
                    global_hard_core = val
            elif item == "nproc":
                if is_unlim and dom == "*":
                    global_nproc_finite = False
                    findings.append({"line": lineno, "severity": "HIGH", "rule": "UNLIMITED_NPROC",
                                     "msg": f"Wildcard '*' has unlimited nproc ({val}), exposing host to fork-bomb DoS."})
                elif dom == "*" and not is_unlim and val.isascii() and val.isdigit() and int(val) > 0:
                    global_nproc_finite = True
            elif item == "memlock" and is_unlim and dom == "*":
                findings.append({"line": lineno, "severity": "HIGH", "rule": "UNLIMITED_MEMLOCK",
                                 "msg": f"Wildcard '*' has unlimited memlock ({val}), allowing memory exhaustion DoS."})

    if global_hard_core != "0":
        findings.append({"line": 0, "severity": "HIGH", "rule": "MISSING_HARD_CORE_0",
                         "msg": "Effective '* hard core 0' rule missing or overridden in limits.conf (CIS 1.5.4)."})
    if not global_nproc_finite:
        findings.append({"line": 0, "severity": "MEDIUM", "rule": "MISSING_GLOBAL_NPROC_CAP",
                         "msg": "No finite global '*' nproc cap configured against fork-bomb DoS."})

    if has_coredump_section:
        st, sl = coredump_cfg.get("storage", ("external", 0))
        if st != "none":
            findings.append({"line": sl, "severity": "HIGH", "rule": "COREDUMP_STORAGE_ENABLED",
                             "msg": f"coredump.conf Storage={st} persists crash memory; set Storage=none (CIS 1.5.4)."})
        psm, pl = coredump_cfg.get("processsizemax", ("", 0))
        if psm != "0":
            findings.append({"line": pl, "severity": "MEDIUM", "rule": "COREDUMP_SIZE_NONZERO",
                             "msg": f"coredump.conf ProcessSizeMax={psm or 'unset'}; set ProcessSizeMax=0."})
    return findings

def self_test():
    bad_override = """
* hard core 0
* hard core 100000
* hard nproc -1
* hard memlock -1
bob hard nproc 100
[Coredump]
"""
    good = """
* hard core 0
* soft nproc 1024
* hard nproc 2048
[Coredump]
Storage=none
ProcessSizeMax=0
"""
    fb = audit_limits_and_coredump(bad_override)
    fg = audit_limits_and_coredump(good)
    rules = {x["rule"] for x in fb}
    for req in ("NONZERO_COREDUMP", "MISSING_HARD_CORE_0", "UNLIMITED_NPROC", "UNLIMITED_MEMLOCK", "MISSING_GLOBAL_NPROC_CAP", "COREDUMP_STORAGE_ENABLED"):
        assert req in rules, f"Expected {req} in {rules}"
    assert len(fg) == 0, f"Expected 0 findings on hardened, got {fg}"
    print(f"[PASS] coredump_limits_auditor self-test passed ({len(fb)} findings on bypass/bad, 0 on hardened).")

def main():
    ap = argparse.ArgumentParser(description="Audit limits.conf & coredump.conf for CIS hardening.")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    text = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
    print(json.dumps(audit_limits_and_coredump(text), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
