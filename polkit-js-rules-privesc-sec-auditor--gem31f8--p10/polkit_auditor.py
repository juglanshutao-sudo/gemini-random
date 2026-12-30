#!/usr/bin/env python3
"""Linux Polkit (/etc/polkit-1/rules.d/*.rules) JS Privilege-Escalation Auditor.

V3 Hardened:
- String- and regex-literal-aware JS comment stripping (`//`, `/* */`, `/regex/`)
- Supports both brace-body callbacks and expression-body arrow functions
- Detects indirect `polkit.Result.YES` via variable assignment
- Does not credit negated `!subject.isInGroup(...)` as an allowlist check
- Flags broad `org.` and `org.freedesktop.` prefixes
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Tuple


@dataclass
class Finding:
    rule_id: str
    severity: str
    block_type: str
    line: int
    message: str
    remediation: str


_REGEX_PREV_CHARS = set("(=,:[!&|?{};\n")


def _can_start_regex(out: List[str]) -> bool:
    """Heuristic check for whether '/' begins a JS regex literal rather than division."""
    j = len(out) - 1
    while j >= 0 and out[j] in (" ", "\t", "\r"):
        j -= 1
    if j < 0:
        return True
    if out[j] in _REGEX_PREV_CHARS:
        return True
    # Check preceding keyword like `return /.../`
    tail = "".join(out[max(0, j - 8) : j + 1])
    return bool(re.search(r"\b(?:return|case|throw|in|of)$", tail))


def strip_js_comments(code: str) -> str:
    """Strip // and /* */ comments while preserving strings, regex literals, and line numbers."""
    out: List[str] = []
    i = 0
    n = len(code)
    in_str = ""
    escaped = False

    while i < n:
        ch = code[i]
        if in_str:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == in_str:
                in_str = ""
            i += 1
            continue

        if ch in ('"', "'", "`"):
            in_str = ch
            out.append(ch)
            i += 1
            continue

        if ch == "/" and i + 1 < n and code[i + 1] == "/":
            i += 2
            while i < n and code[i] != "\n":
                i += 1
            continue

        if ch == "/" and i + 1 < n and code[i + 1] == "*":
            i += 2
            while i + 1 < n and not (code[i] == "*" and code[i + 1] == "/"):
                if code[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
            continue

        # JS regex literal: /pattern/flags (skip quotes inside regex so they don't desync lexer)
        if ch == "/" and _can_start_regex(out):
            out.append(ch)
            i += 1
            in_class = False
            r_esc = False
            while i < n and code[i] != "\n":
                rc = code[i]
                out.append(rc)
                i += 1
                if r_esc:
                    r_esc = False
                elif rc == "\\":
                    r_esc = True
                elif rc == "[":
                    in_class = True
                elif rc == "]":
                    in_class = False
                elif rc == "/" and not in_class:
                    break
            continue

        out.append(ch)
        i += 1
    return "".join(out)


def extract_rule_blocks(clean_code: str) -> List[Tuple[str, int, str]]:
    """Extract (block_type, start_line, body) for addRule and addAdminRule calls.

    Handles both block-body callbacks (`{ ... }`) and expression-body arrow
    functions (`(action, subject) => polkit.Result.YES`).
    """
    blocks: List[Tuple[str, int, str]] = []
    pattern = re.compile(r"polkit\.(addRule|addAdminRule)\s*\(")
    for m in pattern.finditer(clean_code):
        kind = m.group(1)
        start_line = clean_code[: m.start()].count("\n") + 1
        # Scan balanced parentheses of polkit.addRule(...)
        p_depth = 1
        in_str = ""
        escaped = False
        idx = m.end()
        n = len(clean_code)
        end_call = -1
        while idx < n:
            ch = clean_code[idx]
            if in_str:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == in_str:
                    in_str = ""
                idx += 1
                continue
            if ch in ('"', "'", "`"):
                in_str = ch
                idx += 1
                continue
            if ch == "(":
                p_depth += 1
            elif ch == ")":
                p_depth -= 1
                if p_depth == 0:
                    end_call = idx
                    break
            idx += 1
        if end_call != -1:
            call_arg = clean_code[m.end() : end_call]
            blocks.append((kind, start_line, call_arg))
    return blocks


def audit_polkit(code: str) -> List[Finding]:
    findings: List[Finding] = []
    clean = strip_js_comments(code)
    blocks = extract_rule_blocks(clean)

    for kind, start_line, body in blocks:
        # PK-003: polkit.spawn() command execution
        if re.search(r"\bpolkit\.spawn\s*\(", body):
            findings.append(
                Finding(
                    rule_id="PK-003",
                    severity="CRITICAL",
                    block_type=kind,
                    line=start_line,
                    message="Rule invokes 'polkit.spawn()', executing external commands from polkitd context.",
                    remediation="Avoid polkit.spawn() in authorization rules; handle actions in dedicated services.",
                )
            )

        if kind == "addRule":
            # Detect direct return, arrow return, or variable assignment referencing polkit.Result.YES
            grants_yes = bool(re.search(r"\bpolkit\.Result\.YES\b", body))
            if not grants_yes:
                continue

            # Positive (non-negated) group or user check
            has_group_or_user = bool(
                re.search(r"(?<![!\w])subject\.isInGroup\s*\(", body)
                or re.search(r"\bsubject\.user\s*===?", body)
            )
            has_local_active = bool(
                re.search(r"(?<![!\w])subject\.local\b", body)
                or re.search(r"(?<![!\w])subject\.active\b", body)
            )

            # PK-001: Unconditional YES
            if not has_group_or_user and not has_local_active:
                findings.append(
                    Finding(
                        rule_id="PK-001",
                        severity="CRITICAL",
                        block_type=kind,
                        line=start_line,
                        message="Rule grants polkit.Result.YES without verifying subject group, user, or local session.",
                        remediation="Require both subject.isInGroup('<trusted-group>') and subject.local && subject.active.",
                    )
                )
            # PK-004: Local/active only without group/user restriction
            elif has_local_active and not has_group_or_user:
                findings.append(
                    Finding(
                        rule_id="PK-004",
                        severity="HIGH",
                        block_type=kind,
                        line=start_line,
                        message="Rule grants polkit.Result.YES solely on subject.local/active without group or user check.",
                        remediation="Add subject.isInGroup('<admin-or-service-group>') or specific subject.user restriction.",
                    )
                )

            # PK-002: Overly broad action.id check (or missing action.id check)
            has_action_check = bool(re.search(r"\baction\.id\b", body))
            broad_prefix = bool(
                re.search(
                    r'action\.id\.(?:indexOf|startsWith)\s*\(\s*["\'](?:org\.freedesktop\.|org\.)["\']\s*\)',
                    body,
                )
                or re.search(r"action\.id\.match\s*\(\s*/\^?org\\\.(?:freedesktop\\\.)?/", body)
            )
            if not has_action_check or broad_prefix:
                reason = (
                    "matches overly broad 'org.'/'org.freedesktop.' prefix"
                    if broad_prefix
                    else "omits any action.id restriction"
                )
                findings.append(
                    Finding(
                        rule_id="PK-002",
                        severity="HIGH",
                        block_type=kind,
                        line=start_line,
                        message=f"Rule returning YES {reason}, exposing unrelated privileged D-Bus actions.",
                        remediation="Match exact action.id string(s) (e.g., action.id === 'org.freedesktop.systemd1.manage-units').",
                    )
                )

        elif kind == "addAdminRule":
            if re.search(r'["\']unix-group:(?:users|nogroup|everyone)["\']', body):
                findings.append(
                    Finding(
                        rule_id="PK-005",
                        severity="HIGH",
                        block_type=kind,
                        line=start_line,
                        message="addAdminRule grants administrator identity to overly broad group (users/nogroup/everyone).",
                        remediation="Restrict admin identities to 'unix-group:wheel' or 'unix-group:sudo'.",
                    )
                )

    return findings


def run_self_test() -> int:
    # 1. Hardened rule with commented-out dangerous code & URL in string -> 0 findings
    hardened = """
    /*
    polkit.addRule(function(action, subject) {
        return polkit.Result.YES;
    });
    */
    polkit.addRule(function(action, subject) {
        var doc = "https://example.org/polkit // not a comment";
        if (action.id === "org.freedesktop.systemd1.manage-units" &&
            action.lookup("unit") === "nginx.service" &&
            subject.isInGroup("deploy") &&
            subject.local && subject.active) {
            return polkit.Result.YES;
        }
    });
    """
    assert audit_polkit(hardened) == [], f"Unexpected findings: {audit_polkit(hardened)}"

    # 2. Unconditional YES + missing action.id + polkit.spawn
    vuln1 = """
    polkit.addRule(function(action, subject) {
        polkit.spawn(["/usr/local/bin/helper", subject.user]);
        return polkit.Result.YES;
    });
    """
    ids1 = {f.rule_id for f in audit_polkit(vuln1)}
    assert {"PK-001", "PK-002", "PK-003"}.issubset(ids1), ids1

    # 3. Broad prefix + local-only + broad addAdminRule
    vuln2 = """
    polkit.addRule(function(action, subject) {
        if (action.id.indexOf("org.freedesktop.") == 0 && subject.local && subject.active) {
            return polkit.Result.YES;
        }
    });
    polkit.addAdminRule(function(action, subject) {
        return ["unix-group:users"];
    });
    """
    ids2 = {f.rule_id for f in audit_polkit(vuln2)}
    assert {"PK-002", "PK-004", "PK-005"}.issubset(ids2), ids2

    # 4. V3 Adversarial tests: regex with quote, arrow function, indirect var, negated group, broad "org."
    adv = """
    var r = /"/;
    polkit.addRule((action, subject) => polkit.Result.YES);
    polkit.addRule(function(action, subject) {
        var res = polkit.Result.YES;
        if (action.id.startsWith("org.") && !subject.isInGroup("blocked")) {
            return res;
        }
    });
    """
    f_adv = audit_polkit(adv)
    ids_adv = {f.rule_id for f in f_adv}
    assert {"PK-001", "PK-002"}.issubset(ids_adv), ids_adv
    assert sum(1 for f in f_adv if f.rule_id == "PK-001") == 2, f_adv

    print("SELF-TEST PASSED: 4/4 Polkit JS privilege-escalation audit suites verified (V3 hardened).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Linux Polkit JS rules for privilege escalation")
    parser.add_argument("rules_file", nargs="?", type=Path, help="Path to .rules file")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    parser.add_argument("--self-test", action="store_true", help="Run built-in verification suite")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()
    if not args.rules_file:
        parser.error("Provide a path to a Polkit .rules file or --self-test")

    findings = audit_polkit(args.rules_file.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps({"total": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        if not findings:
            print("OK: 0 findings.")
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.block_type}:{f.line}) {f.message}")
    return 1 if any(f.severity in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
