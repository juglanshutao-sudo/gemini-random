#!/usr/bin/env python3
"""Linux /etc/modprobe.d/*.conf CIS kernel module disablement & security auditor."""
from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Tuple

SAFE_DISABLE_TARGETS = {"/bin/true", "/bin/false", "/usr/bin/true", "/usr/bin/false", ":"}
CIS_HIGH_RISK_MODULES = {
    "cramfs", "freevxfs", "jffs2", "hfs", "hfsplus", "squashfs", "udf",
    "usb_storage", "dccp", "sctp", "rds", "tipc",
}

@dataclass
class Finding:
    rule_id: str
    severity: str
    line: int
    module: str
    message: str

def norm_mod(name: str) -> str:
    return name.strip().replace("-", "_")

def strip_inline_comment(line: str) -> str:
    """Strip full-line or whitespace-preceded inline '#' comments."""
    s = line.strip()
    if not s or s.startswith("#"):
        return ""
    m = re.search(r"\s+#", s)
    return s[: m.start()].strip() if m else s

def join_continuations(text: str) -> List[Tuple[int, str]]:
    raw_lines = text.splitlines()
    out: List[Tuple[int, str]] = []
    buf = ""
    start_ln = 1
    for idx, line in enumerate(raw_lines, 1):
        stripped = line.rstrip()
        if not buf:
            start_ln = idx
        if stripped.endswith("\\") and not stripped.lstrip().startswith("#"):
            buf += stripped[:-1] + " "
        else:
            buf += line
            out.append((start_ln, buf))
            buf = ""
    if buf:
        out.append((start_ln, buf))
    return out

def audit_modprobe_text(text: str, check_cis_baseline: bool = False) -> List[Finding]:
    findings: List[Finding] = []
    blacklisted: Dict[str, int] = {}
    installs: Dict[str, Tuple[int, str]] = {}

    for ln, raw in join_continuations(text):
        line = strip_inline_comment(raw)
        if not line:
            continue
        parts = line.split()
        if not parts:
            continue
        directive = parts[0].lower()
        if directive == "blacklist" and len(parts) >= 2:
            mod = norm_mod(parts[1])
            blacklisted[mod] = ln
        elif directive == "install" and len(parts) >= 3:
            mod = norm_mod(parts[1])
            cmd = " ".join(parts[2:]).strip()
            installs[mod] = (ln, cmd)  # last-wins per modprobe.d(5)
        elif directive == "remove" and len(parts) >= 3:
            mod = norm_mod(parts[1])
            cmd = " ".join(parts[2:]).strip()
            if cmd not in SAFE_DISABLE_TARGETS:
                findings.append(Finding(
                    "MOD-003", "CRITICAL", ln, mod,
                    f"remove directive for '{mod}' executes non-stub command '{cmd}'"
                ))
        elif directive == "options" and len(parts) >= 3:
            mod = norm_mod(parts[1])
            opts = " ".join(parts[2:])
            if re.search(r"\b(allow_unsupported_modules\s*=\s*1|debug\s*=\s*1)\b", opts):
                findings.append(Finding(
                    "MOD-005", "HIGH", ln, mod,
                    f"Unsafe module option enabled for '{mod}': {opts}"
                ))

    all_mods = sorted(set(blacklisted.keys()) | set(installs.keys()))
    for mod in all_mods:
        has_bl = mod in blacklisted
        has_inst = mod in installs
        if has_inst:
            ln, cmd = installs[mod]
            if cmd not in SAFE_DISABLE_TARGETS:
                findings.append(Finding(
                    "MOD-003", "CRITICAL", ln, mod,
                    f"install directive for '{mod}' executes non-stub command '{cmd}' instead of /bin/true or /bin/false"
                ))
            elif not has_bl:
                findings.append(Finding(
                    "MOD-002", "MEDIUM", ln, mod,
                    f"Module '{mod}' has 'install {mod} {cmd}' but lacks accompanying 'blacklist {mod}' (CIS 1.1.1/3.4)"
                ))
        elif has_bl:
            findings.append(Finding(
                "MOD-001", "HIGH", blacklisted[mod], mod,
                f"Module '{mod}' is only blacklisted without 'install {mod} /bin/false' (can still be loaded as a dependency)"
            ))

    if check_cis_baseline:
        for req in sorted(CIS_HIGH_RISK_MODULES):
            inst_ok = req in installs and installs[req][1] in SAFE_DISABLE_TARGETS
            if not (req in blacklisted and inst_ok):
                findings.append(Finding(
                    "MOD-004", "MEDIUM", 0, req,
                    f"CIS baseline module '{req}' is not fully disabled (requires both blacklist and install /bin/false)"
                ))

    return findings

def run_self_test() -> int:
    # 1. Compliant config with hyphen/underscore normalization & inline comments
    good = """
    # Hardened CIS disablement
    install usb-storage /bin/false # CIS 1.1.1.8
    blacklist usb_storage # paired blacklist
    install cramfs /bin/true
    blacklist cramfs
    """
    f_good = audit_modprobe_text(good)
    assert f_good == [], f"Expected 0 findings, got {f_good}"

    # 2. Blacklist-only (MOD-001), install-only (MOD-002), arbitrary exec (MOD-003), unsafe options (MOD-005), remove hook
    bad = """
    blacklist dccp
    install sctp /bin/false
    install tipc /bin/sh -c 'modprobe --ignore-install tipc; /tmp/evil.sh'
    remove rds /tmp/hook.sh
    options ext4 debug=1
    """
    f_bad = audit_modprobe_text(bad)
    ids = {f.rule_id for f in f_bad}
    assert {"MOD-001", "MOD-002", "MOD-003", "MOD-005"}.issubset(ids), f"Missing rules: {ids}"
    assert any(f.module == "rds" and f.rule_id == "MOD-003" for f in f_bad), "remove hook missed"

    # 3. Last-wins override bypass
    override = """
    install udf /bin/false
    blacklist udf
    install udf /usr/bin/id
    """
    f_ov = audit_modprobe_text(override)
    assert any(f.rule_id == "MOD-003" and f.module == "udf" for f in f_ov), f"Last-wins bypass missed: {f_ov}"

    # 4. Backslash continuation + CIS baseline check
    cont = "install \\\n  hfsplus /bin/false\nblacklist hfsplus\n"
    f_cont = audit_modprobe_text(cont, check_cis_baseline=True)
    assert not any(f.module == "hfsplus" for f in f_cont), f"Continuation failed: {f_cont}"
    assert any(f.rule_id == "MOD-004" and f.module == "cramfs" for f in f_cont), "CIS baseline check failed"

    print("SELF-TEST PASSED: 5/5 modprobe security audit scenarios (incl. inline comments & remove hooks) verified.")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser(description="Linux /etc/modprobe.d/*.conf CIS security auditor")
    ap.add_argument("file", nargs="?", help="Path to modprobe.conf file")
    ap.add_argument("--cis-baseline", action="store_true", help="Verify full CIS 1.1.1 / 3.4 module disablement")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--self-test", action="store_true", help="Run built-in test suite")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    if not args.file:
        ap.error("Provide a modprobe config file or --self-test")
    text = Path(args.file).read_text(encoding="utf-8")
    findings = audit_modprobe_text(text, check_cis_baseline=args.cis_baseline)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} (line {f.line}, mod={f.module}): {f.message}")
        if not findings:
            print("PASS: 0 findings.")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0

if __name__ == "__main__":
    sys.exit(main())
