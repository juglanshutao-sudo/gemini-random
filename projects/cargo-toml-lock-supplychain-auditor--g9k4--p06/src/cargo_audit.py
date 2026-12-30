#!/usr/bin/env python3
"""Offline Rust Cargo.toml & Cargo.lock supply-chain and workspace drift auditor."""
from __future__ import annotations
import argparse, json, pathlib, re, sys, tomllib
from dataclasses import dataclass, asdict

POPULAR_CRATES = {"serde", "tokio", "reqwest", "clap", "rand", "regex", "chrono", "anyhow", "thiserror", "axum", "hyper"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    crate: str
    message: str


def _levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]


def audit_cargo(cargo_toml_text: str, cargo_lock_text: str | None = None) -> list[Finding]:
    findings: list[Finding] = []
    data = tomllib.loads(cargo_toml_text)

    dep_sections = [
        ("dependencies", data.get("dependencies", {})),
        ("dev-dependencies", data.get("dev-dependencies", {})),
        ("build-dependencies", data.get("build-dependencies", {})),
        ("workspace.dependencies", data.get("workspace", {}).get("dependencies", {})),
    ]

    declared_crates: set[str] = set()
    for sec_name, deps in dep_sections:
        if not isinstance(deps, dict):
            continue
        for name, spec in deps.items():
            declared_crates.add(name)
            # Typosquat check
            if name not in POPULAR_CRATES:
                for pop in POPULAR_CRATES:
                    if _levenshtein(name.lower(), pop) == 1:
                        findings.append(Finding("CRG001", "HIGH", name, f"Possible typosquat of popular crate '{pop}' in [{sec_name}]"))
                        break
            if isinstance(spec, str):
                if spec.strip() == "*":
                    findings.append(Finding("CRG002", "HIGH", name, f"Wildcard version '*' in [{sec_name}] causes non-reproducible builds & lock drift"))
            elif isinstance(spec, dict):
                ver = str(spec.get("version", "")).strip()
                if ver == "*":
                    findings.append(Finding("CRG002", "HIGH", name, f"Wildcard version '*' in [{sec_name}]"))
                if "git" in spec:
                    git_url = str(spec["git"])
                    if git_url.startswith("http://"):
                        findings.append(Finding("CRG003", "CRITICAL", name, f"Insecure plaintext http:// git dependency: {git_url}"))
                    if "rev" not in spec:
                        findings.append(Finding("CRG004", "HIGH", name, f"Git dependency '{name}' is not pinned to an immutable 'rev' commit hash"))
                if "path" in spec:
                    p_str = str(spec["path"])
                    if p_str.startswith("/") or re.match(r"^[A-Za-z]:\\", p_str):
                        findings.append(Finding("CRG005", "MEDIUM", name, f"Absolute local path dependency '{p_str}' breaks portable builds"))

    # Check [patch.crates-io] shadowing
    patches = data.get("patch", {})
    if isinstance(patches, dict):
        for reg_name, pmap in patches.items():
            if isinstance(pmap, dict):
                for cname, pspec in pmap.items():
                    if isinstance(pspec, dict) and "git" in pspec and "rev" not in pspec:
                        findings.append(Finding("CRG006", "HIGH", cname, f"[patch.{reg_name}] overrides '{cname}' with unpinned git branch/tag"))
                    elif isinstance(pspec, dict) and "path" in pspec:
                        findings.append(Finding("CRG007", "MEDIUM", cname, f"[patch.{reg_name}] shadows registry crate '{cname}' with local path"))

    # Check Cargo.lock checksums & missing lock entries
    if cargo_lock_text is not None:
        lock_data = tomllib.loads(cargo_lock_text)
        pkgs = lock_data.get("package", [])
        locked_names = set()
        for pkg in pkgs:
            pname = pkg.get("name", "")
            locked_names.add(pname)
            src = str(pkg.get("source", ""))
            if src.startswith("registry+") and not pkg.get("checksum"):
                findings.append(Finding("CRG008", "CRITICAL", pname, f"Registry package '{pname}' in Cargo.lock is missing a SHA-256 checksum"))
        for cname in sorted(declared_crates):
            if cname not in locked_names:
                findings.append(Finding("CRG009", "MEDIUM", cname, f"Declared dependency '{cname}' missing from Cargo.lock (workspace/lock drift)"))

    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Cargo.toml and Cargo.lock supply-chain security")
    ap.add_argument("cargo_toml", type=pathlib.Path)
    ap.add_argument("--lock", type=pathlib.Path, default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    lock_text = args.lock.read_text(encoding="utf-8") if args.lock and args.lock.exists() else None
    findings = audit_cargo(args.cargo_toml.read_text(encoding="utf-8"), lock_text)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.crate}): {f.message}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
