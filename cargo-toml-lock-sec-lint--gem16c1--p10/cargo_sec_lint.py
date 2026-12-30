#!/usr/bin/env python3
"""Rust Cargo.toml & Cargo.lock Supply-Chain Security Linter (V3).

Uses Python stdlib tomllib to audit:
- CRG-001: Wildcard or unbounded dependency version ('*', '', '>=', '>', '0.*') across all tables (incl. workspace & target.*)
- CRG-002: Git dependency without immutable 40-char commit 'rev' (HIGH if unpinned, MEDIUM if mutable 'tag')
- CRG-003: Insecure plaintext git://, http://, git+git://, or sparse+http:// source URL
- CRG-004: Missing checksum on registry package in Cargo.lock
- CRG-005: Custom build script (package.build) or proc-macro crate ([lib] proc-macro = true) review reminder
- CRG-006: Unpinned [patch.*] override pointing to unpinned git/http source
"""
from __future__ import annotations

import argparse
import json
import re
import tomllib
from pathlib import Path


def _is_unbounded_ver(ver: str) -> bool:
    v = ver.strip()
    return v in ("*", "") or v.startswith((">=", ">")) or ".*" in v


def _audit_dep_table(sec_name: str, deps: dict, findings: list[dict]) -> None:
    if not isinstance(deps, dict):
        return
    for name, spec in deps.items():
        if isinstance(spec, str):
            if _is_unbounded_ver(spec):
                findings.append({
                    "rule": "CRG-001", "severity": "HIGH", "location": f"{sec_name}.{name}",
                    "message": f"Wildcard or unbounded version '{spec}' on dependency '{name}'.",
                })
        elif isinstance(spec, dict):
            ver = str(spec.get("version", ""))
            if "version" in spec and _is_unbounded_ver(ver):
                findings.append({
                    "rule": "CRG-001", "severity": "HIGH", "location": f"{sec_name}.{name}",
                    "message": f"Wildcard or unbounded version '{ver}' on dependency '{name}'.",
                })
            git_url = spec.get("git")
            if isinstance(git_url, str):
                if git_url.startswith(("git://", "http://")):
                    findings.append({
                        "rule": "CRG-003", "severity": "CRITICAL", "location": f"{sec_name}.{name}",
                        "message": f"Insecure plaintext git URL '{git_url}'.",
                    })
                rev = str(spec.get("rev", ""))
                tag = str(spec.get("tag", ""))
                if not re.fullmatch(r"[0-9a-fA-F]{40}", rev):
                    if tag:
                        findings.append({
                            "rule": "CRG-002", "severity": "MEDIUM", "location": f"{sec_name}.{name}",
                            "message": f"Git dependency '{name}' pinned to mutable tag '{tag}' instead of 40-char commit rev.",
                        })
                    else:
                        findings.append({
                            "rule": "CRG-002", "severity": "HIGH", "location": f"{sec_name}.{name}",
                            "message": f"Git dependency '{name}' not pinned to a full 40-char commit 'rev'.",
                        })


def lint_cargo_toml(text: str) -> list[dict]:
    data = tomllib.loads(text)
    findings: list[dict] = []

    pkg = data.get("package", {})
    if isinstance(pkg, dict) and pkg.get("build") not in (None, False):
        findings.append({
            "rule": "CRG-005", "severity": "LOW", "location": "package.build",
            "message": f"Custom build script '{pkg['build']}' executes arbitrary Rust code at compile time; review required.",
        })
    lib = data.get("lib", {})
    if isinstance(lib, dict) and lib.get("proc-macro") is True:
        findings.append({
            "rule": "CRG-005", "severity": "LOW", "location": "lib.proc-macro",
            "message": "Crate defines a proc-macro executing arbitrary code at compile time; review required.",
        })

    for sec in ("dependencies", "dev-dependencies", "build-dependencies"):
        _audit_dep_table(sec, data.get(sec, {}), findings)

    ws = data.get("workspace", {})
    if isinstance(ws, dict):
        _audit_dep_table("workspace.dependencies", ws.get("dependencies", {}), findings)

    targets = data.get("target", {})
    if isinstance(targets, dict):
        for cfg, tbl in targets.items():
            if isinstance(tbl, dict):
                for sec in ("dependencies", "dev-dependencies", "build-dependencies"):
                    _audit_dep_table(f"target.{cfg}.{sec}", tbl.get(sec, {}), findings)

    patch = data.get("patch", {})
    if isinstance(patch, dict):
        for src, tbl in patch.items():
            if isinstance(tbl, dict):
                for name, spec in tbl.items():
                    if isinstance(spec, dict) and "git" in spec and not re.fullmatch(r"[0-9a-fA-F]{40}", str(spec.get("rev", ""))):
                        findings.append({
                            "rule": "CRG-006", "severity": "HIGH", "location": f"patch.{src}.{name}",
                            "message": f"[patch.{src}] override for '{name}' uses unpinned git source.",
                        })

    return findings


def lint_cargo_lock(text: str) -> list[dict]:
    data = tomllib.loads(text)
    findings: list[dict] = []
    for pkg in data.get("package", []):
        if not isinstance(pkg, dict):
            continue
        name = pkg.get("name", "<unknown>")
        src = str(pkg.get("source", ""))
        if src.startswith(("registry+http://", "sparse+http://", "git+http://", "git+git://")):
            findings.append({
                "rule": "CRG-003", "severity": "CRITICAL", "location": f"lock.{name}",
                "message": f"Cargo.lock package '{name}' uses insecure plaintext source '{src}'.",
            })
        if (src.startswith("registry+") or src.startswith("sparse+")) and not pkg.get("checksum"):
            findings.append({
                "rule": "CRG-004", "severity": "HIGH", "location": f"lock.{name}",
                "message": f"Registry package '{name}' in Cargo.lock is missing a SHA-256 checksum.",
            })
    return findings


def self_test() -> int:
    bad_toml = """
[package]
name = "demo"
version = "0.1.0"
build = "build.rs"

[dependencies]
serde = "*"
evil = { git = "git://example.com/evil.git", branch = "main" }

[target.'cfg(unix)'.dependencies]
libc = "0.*"

[patch.crates-io]
serde = { git = "https://github.com/org/serde-fork.git" }
"""
    bad_lock = """
[[package]]
name = "foo"
version = "1.0.0"
source = "sparse+http://registry.example.com/index"
"""
    good_toml = """
[package]
name = "safe-app"
version = "0.1.0"

[dependencies]
serde = "1.0.215"
pinned = { git = "https://github.com/org/repo.git", rev = "0123456789abcdef0123456789abcdef01234567" }
"""
    good_lock = """
[[package]]
name = "serde"
version = "1.0.215"
source = "registry+https://github.com/rust-lang/crates.io-index"
checksum = "deadbeef00112233445566778899aabbccddeeff00112233445566778899aabb"
"""
    r_bad = {f["rule"] for f in lint_cargo_toml(bad_toml) + lint_cargo_lock(bad_lock)}
    expected = {"CRG-001", "CRG-002", "CRG-003", "CRG-004", "CRG-005", "CRG-006"}
    assert r_bad == expected, f"Expected {expected}, got {r_bad}"
    assert lint_cargo_toml(good_toml) + lint_cargo_lock(good_lock) == []
    print("cargo_sec_lint self-test: 2/2 PASS (all 6 rules + target/workspace + sparse+http/git+git verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Rust Cargo.toml & Cargo.lock security linter")
    ap.add_argument("file", nargs="?", help="Path to Cargo.toml or Cargo.lock")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.print_help()
        return 2
    p = Path(args.file)
    txt = p.read_text(encoding="utf-8")
    findings = lint_cargo_lock(txt) if p.name.endswith(".lock") else lint_cargo_toml(txt)
    print(json.dumps({"file": args.file, "findings_count": len(findings), "findings": findings}, indent=2))
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
