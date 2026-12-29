"""Offline Go go.mod / go.sum dependency hygiene & supply-chain auditor."""
from __future__ import annotations

import argparse
import json
import os
import re
from dataclasses import asdict, dataclass


@dataclass
class Finding:
    rule_id: str
    severity: str
    location: str
    message: str


KNOWN_TYPOSQUATS = {
    "github.com/boltdb-go/bolt",
    "github.com/shopsprint/decimal",
    "github.com/xinfeisoft/crypto",
}
PSEUDO_VER_RE = re.compile(r"^v\d+\.\d+\.\d+-(?:0\.)?\d{14}-[0-9a-f]{12}(?:\+incompatible)?$")
SEMVER_MAJOR_RE = re.compile(r"^v(\d+)\.")
SUM_HASH_RE = re.compile(r"^h1:[A-Za-z0-9+/=]{40,}$")


def parse_go_mod(text: str) -> dict:
    module_path = None
    go_ver = None
    toolchain = None
    requires: list[tuple[str, str, bool, int]] = []
    replaces: list[tuple[str, str, int]] = []
    excludes: list[tuple[str, str, int]] = []

    block: str | None = None
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("//", 1)[0].strip()
        is_indirect = "// indirect" in raw
        if not line:
            continue
        if line == ")":
            block = None
            continue
        if block is None:
            if line.startswith("module "):
                module_path = line.split()[1]
            elif line.startswith("go "):
                go_ver = line.split()[1]
            elif line.startswith("toolchain "):
                toolchain = line.split()[1]
            elif line.startswith("require ("):
                block = "require"
            elif line.startswith("replace ("):
                block = "replace"
            elif line.startswith("exclude ("):
                block = "exclude"
            elif line.startswith("require "):
                parts = line.split()
                if len(parts) >= 3:
                    requires.append((parts[1], parts[2], is_indirect, lineno))
            elif line.startswith("replace "):
                body = line[len("replace "):].strip()
                if "=>" in body:
                    lhs, rhs = [x.strip() for x in body.split("=>", 1)]
                    replaces.append((lhs, rhs, lineno))
            elif line.startswith("exclude "):
                parts = line.split()
                if len(parts) >= 3:
                    excludes.append((parts[1], parts[2], lineno))
        else:
            if block == "require":
                parts = line.split()
                if len(parts) >= 2:
                    requires.append((parts[0], parts[1], is_indirect, lineno))
            elif block == "replace" and "=>" in line:
                lhs, rhs = [x.strip() for x in line.split("=>", 1)]
                replaces.append((lhs, rhs, lineno))
            elif block == "exclude":
                parts = line.split()
                if len(parts) >= 2:
                    excludes.append((parts[0], parts[1], lineno))

    return {
        "module": module_path,
        "go": go_ver,
        "toolchain": toolchain,
        "requires": requires,
        "replaces": replaces,
        "excludes": excludes,
    }


def parse_go_sum(text: str) -> tuple[dict[tuple[str, str], set[str]], list[tuple[int, str]]]:
    entries: dict[tuple[str, str], set[str]] = {}
    bad_lines: list[tuple[int, str]] = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 3 or not SUM_HASH_RE.match(parts[2]):
            bad_lines.append((lineno, line))
            continue
        mod, ver, h = parts
        base_ver = ver[:-7] if ver.endswith("/go.mod") else ver
        kind = "gomod" if ver.endswith("/go.mod") else "zip"
        entries.setdefault((mod, base_ver), set()).add(kind)
    return entries, bad_lines


def audit_go_supplychain(mod_text: str, sum_text: str | None = None, filename: str = "go.mod") -> dict:
    findings: list[Finding] = []
    parsed = parse_go_mod(mod_text)

    if not parsed["go"]:
        findings.append(Finding("GOM001", "MEDIUM", filename, "Missing 'go' version directive in go.mod."))
    if parsed["toolchain"] and parsed["toolchain"] != "local":
        findings.append(Finding("GOM002", "LOW", filename, f"go.mod declares remote 'toolchain {parsed['toolchain']}'; verify GOSUMDB/proxy pinning (golang/go#79070)."))

    replaced_mods = set()
    for lhs, rhs, lineno in parsed["replaces"]:
        lhs_mod = lhs.split()[0]
        replaced_mods.add(lhs_mod)
        if rhs.startswith(".") or rhs.startswith("/") or rhs.startswith(".."):
            findings.append(Finding("GOM003", "HIGH", f"{filename}:L{lineno}", f"Local filesystem replace '{lhs} => {rhs}' breaks reproducible builds."))
        elif not re.search(r"\sv\d+\.\d+\.\d+", " " + rhs):
            findings.append(Finding("GOM004", "MEDIUM", f"{filename}:L{lineno}", f"Replace directive '{lhs} => {rhs}' does not specify a pinned semver target."))

    sum_entries: dict[tuple[str, str], set[str]] = {}
    if sum_text is not None:
        sum_entries, bad_lines = parse_go_sum(sum_text)
        for lineno, _ in bad_lines:
            findings.append(Finding("GOM005", "CRITICAL", f"go.sum:L{lineno}", "Malformed or non-h1 checksum entry in go.sum (possible tampering/CVE-2026-42501)."))

    for mod, ver, is_indirect, lineno in parsed["requires"]:
        if mod in KNOWN_TYPOSQUATS:
            findings.append(Finding("GOM006", "CRITICAL", f"{filename}:L{lineno}", f"Module '{mod}' matches known Go supply-chain typosquat IOC (golang/go#68669)."))
        if PSEUDO_VER_RE.match(ver):
            findings.append(Finding("GOM007", "MEDIUM", f"{filename}:L{lineno}", f"Unpinned pseudo-version '{mod} {ver}'; prefer tagged releases."))
        m_maj = SEMVER_MAJOR_RE.match(ver)
        if m_maj and int(m_maj.group(1)) >= 2 and "+incompatible" not in ver:
            expected_suffix = f"/v{m_maj.group(1)}"
            if not mod.endswith(expected_suffix):
                findings.append(Finding("GOM008", "HIGH", f"{filename}:L{lineno}", f"Major version '{ver}' lacks matching path suffix '{expected_suffix}' on '{mod}'."))
        if sum_text is not None and mod not in replaced_mods:
            kinds = sum_entries.get((mod, ver), set())
            if not is_indirect and "zip" not in kinds:
                findings.append(Finding("GOM009", "HIGH", f"{filename}:L{lineno}", f"Direct dependency '{mod} {ver}' missing full archive checksum in go.sum."))
            elif "gomod" not in kinds and "zip" not in kinds:
                findings.append(Finding("GOM009", "MEDIUM", f"{filename}:L{lineno}", f"Dependency '{mod} {ver}' has no checksum entry in go.sum."))

    return {
        "file": filename,
        "module": parsed["module"],
        "requires_count": len(parsed["requires"]),
        "finding_count": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Go go.mod / go.sum Supply-Chain Auditor")
    ap.add_argument("go_mod", help="Path to go.mod")
    ap.add_argument("--go-sum", help="Optional path to go.sum (auto-detected alongside go.mod if omitted)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    with open(args.go_mod, encoding="utf-8") as f:
        mod_text = f.read()
    sum_path = args.go_sum or os.path.join(os.path.dirname(os.path.abspath(args.go_mod)), "go.sum")
    sum_text = open(sum_path, encoding="utf-8").read() if os.path.isfile(sum_path) else None
    res = audit_go_supplychain(mod_text, sum_text, filename=args.go_mod)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Go Mod Audit: {res['file']} ({res['requires_count']} deps, {res['finding_count']} findings)")
        for item in res["findings"]:
            print(f"  [{item['severity']:8s}] {item['rule_id']} ({item['location']}): {item['message']}")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in res["findings"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
