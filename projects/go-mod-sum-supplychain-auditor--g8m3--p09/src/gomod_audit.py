"""Offline Go go.mod / go.sum dependency hygiene & supply-chain auditor (V2)."""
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
TAGGED_SEMVER_RE = re.compile(r"^v\d+\.\d+\.\d+(?:\+incompatible)?$")
SEMVER_MAJOR_RE = re.compile(r"^v(\d+)\.")
SUM_HASH_RE = re.compile(r"^h1:[A-Za-z0-9+/=]{40,}$")
WIN_PATH_RE = re.compile(r"^[A-Za-z]:[\\/]")


def parse_go_mod(text: str) -> dict:
    module_path, go_ver, toolchain = None, None, None
    requires: list[tuple[str, str, bool, int]] = []
    replaces: list[tuple[str, str, int]] = []
    excludes: list[tuple[str, str, int]] = []
    retracts: list[tuple[str, int]] = []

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
            m_blk = re.match(r"^(require|replace|exclude|retract)\s*\(", line)
            if m_blk:
                block = m_blk.group(1)
            elif line.startswith("module "):
                module_path = line.split()[1]
            elif line.startswith("go "):
                go_ver = line.split()[1]
            elif line.startswith("toolchain "):
                toolchain = line.split()[1]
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
            elif line.startswith("retract "):
                retracts.append((line[len("retract "):].strip(), lineno))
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
            elif block == "retract":
                retracts.append((line, lineno))

    return {"module": module_path, "go": go_ver, "toolchain": toolchain, "requires": requires, "replaces": replaces, "excludes": excludes, "retracts": retracts}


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
        mod, ver, _ = parts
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
        findings.append(Finding("GOM002", "LOW", filename, f"go.mod declares remote 'toolchain {parsed['toolchain']}' (golang/go#79070)."))

    sum_entries: dict[tuple[str, str], set[str]] = {}
    if sum_text is not None:
        sum_entries, bad_lines = parse_go_sum(sum_text)
        for lineno, _ in bad_lines:
            findings.append(Finding("GOM005", "CRITICAL", f"go.sum:L{lineno}", "Malformed or non-h1 checksum entry in go.sum."))

    replaced_keys: set[tuple[str, str | None]] = set()
    for lhs, rhs, lineno in parsed["replaces"]:
        lhs_parts = lhs.split()
        lhs_mod = lhs_parts[0]
        lhs_ver = lhs_parts[1] if len(lhs_parts) >= 2 else None
        replaced_keys.add((lhs_mod, lhs_ver))
        if rhs.startswith(".") or rhs.startswith("/") or rhs.startswith("..") or WIN_PATH_RE.match(rhs):
            findings.append(Finding("GOM003", "HIGH", f"{filename}:L{lineno}", f"Local filesystem replace '{lhs} => {rhs}'."))
        else:
            rhs_parts = rhs.split()
            rhs_mod = rhs_parts[0]
            rhs_ver = rhs_parts[1] if len(rhs_parts) >= 2 else ""
            if rhs_mod in KNOWN_TYPOSQUATS:
                findings.append(Finding("GOM006", "CRITICAL", f"{filename}:L{lineno}", f"Replace target '{rhs_mod}' matches known Go typosquat IOC."))
            if PSEUDO_VER_RE.match(rhs_ver):
                findings.append(Finding("GOM007", "MEDIUM", f"{filename}:L{lineno}", f"Replace target uses unpinned pseudo-version '{rhs_mod} {rhs_ver}'."))
            elif not TAGGED_SEMVER_RE.match(rhs_ver):
                findings.append(Finding("GOM004", "MEDIUM", f"{filename}:L{lineno}", f"Replace directive '{lhs} => {rhs}' lacks a pinned release semver."))
            if sum_text is not None and rhs_ver and not sum_entries.get((rhs_mod, rhs_ver)):
                findings.append(Finding("GOM009", "HIGH", f"{filename}:L{lineno}", f"Replace target '{rhs_mod} {rhs_ver}' missing checksum in go.sum."))

    for mod, ver, is_indirect, lineno in parsed["requires"]:
        if mod in KNOWN_TYPOSQUATS:
            findings.append(Finding("GOM006", "CRITICAL", f"{filename}:L{lineno}", f"Module '{mod}' matches known Go typosquat IOC."))
        if PSEUDO_VER_RE.match(ver):
            findings.append(Finding("GOM007", "MEDIUM", f"{filename}:L{lineno}", f"Unpinned pseudo-version '{mod} {ver}'."))
        m_maj = SEMVER_MAJOR_RE.match(ver)
        if m_maj and int(m_maj.group(1)) >= 2 and "+incompatible" not in ver:
            maj = m_maj.group(1)
            is_gopkg = mod.startswith("gopkg.in/") and mod.endswith(f".v{maj}")
            if not is_gopkg and not mod.endswith(f"/v{maj}"):
                findings.append(Finding("GOM008", "HIGH", f"{filename}:L{lineno}", f"Major version '{ver}' lacks path suffix '/v{maj}' on '{mod}'."))
        is_replaced = (mod, ver) in replaced_keys or (mod, None) in replaced_keys
        if sum_text is not None and not is_replaced:
            kinds = sum_entries.get((mod, ver), set())
            if not is_indirect and "zip" not in kinds:
                findings.append(Finding("GOM009", "HIGH", f"{filename}:L{lineno}", f"Direct dependency '{mod} {ver}' missing archive checksum in go.sum."))

    return {"file": filename, "module": parsed["module"], "requires_count": len(parsed["requires"]), "finding_count": len(findings), "findings": [asdict(f) for f in findings]}
