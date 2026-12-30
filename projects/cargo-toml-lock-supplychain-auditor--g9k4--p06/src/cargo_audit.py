#!/usr/bin/env python3
"""Offline Rust Cargo.toml & Cargo.lock supply-chain auditor (V2)."""
from __future__ import annotations
import argparse, json, pathlib, re, sys, tomllib
from dataclasses import dataclass, asdict

POPULAR_CRATES = {"serde", "tokio", "reqwest", "clap", "rand", "regex", "chrono", "anyhow", "thiserror", "axum", "hyper"}
SHA_HEX_RE = re.compile(r"^[0-9a-fA-F]{40}$|^[0-9a-fA-F]{64}$")
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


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
    # Scan [target.<cfg>.dependencies / dev-dependencies / build-dependencies]
    for tgt_name, tgt_tbl in data.get("target", {}).items():
        if isinstance(tgt_tbl, dict):
            for k in ("dependencies", "dev-dependencies", "build-dependencies"):
                if isinstance(tgt_tbl.get(k), dict):
                    dep_sections.append((f"target.{tgt_name}.{k}", tgt_tbl[k]))

    declared_crates: set[str] = set()
    for sec_name, deps in dep_sections:
        if not isinstance(deps, dict):
            continue
        for name, spec in deps.items():
            real_name = str(spec.get("package", name)) if isinstance(spec, dict) else name
            declared_crates.add(real_name)
            if real_name not in POPULAR_CRATES:
                for pop in POPULAR_CRATES:
                    if _levenshtein(real_name.lower(), pop) == 1:
                        findings.append(Finding("CRG001", "HIGH", real_name, f"Possible typosquat of popular crate '{pop}' in [{sec_name}]"))
                        break
            if isinstance(spec, str):
                if spec.strip() in {"*", ">=0", ">= 0", ">=0.0.0"} or spec.strip().endswith(".*"):
                    findings.append(Finding("CRG002", "HIGH", real_name, f"Wildcard/unbounded version '{spec}' in [{sec_name}]"))
            elif isinstance(spec, dict):
                ver = str(spec.get("version", "")).strip()
                if ver in {"*", ">=0", ">= 0", ">=0.0.0"} or ver.endswith(".*"):
                    findings.append(Finding("CRG002", "HIGH", real_name, f"Wildcard/unbounded version '{ver}' in [{sec_name}]"))
                if "git" in spec:
                    git_url = str(spec["git"])
                    if git_url.lower().startswith(("http://", "git://")):
                        findings.append(Finding("CRG003", "CRITICAL", real_name, f"Insecure plaintext git dependency: {git_url}"))
                    rev = str(spec.get("rev", "")).strip()
                    if not SHA_HEX_RE.match(rev):
                        findings.append(Finding("CRG004", "HIGH", real_name, f"Git dependency '{real_name}' lacks valid 40/64-hex immutable 'rev' commit hash"))
                if "path" in spec:
                    p_str = str(spec["path"])
                    if p_str.startswith("/") or re.match(r"^[A-Za-z]:\\", p_str):
                        findings.append(Finding("CRG005", "MEDIUM", real_name, f"Absolute local path dependency '{p_str}' breaks portable builds"))

    # Check [patch.*]
    for reg_name, pmap in data.get("patch", {}).items():
        if isinstance(pmap, dict):
            for cname, pspec in pmap.items():
                if isinstance(pspec, dict):
                    if "git" in pspec:
                        gurl = str(pspec["git"])
                        if gurl.lower().startswith(("http://", "git://")):
                            findings.append(Finding("CRG003", "CRITICAL", cname, f"[patch.{reg_name}] uses insecure git URL: {gurl}"))
                        if not SHA_HEX_RE.match(str(pspec.get("rev", "")).strip()):
                            findings.append(Finding("CRG006", "HIGH", cname, f"[patch.{reg_name}] overrides '{cname}' with unpinned git rev"))
                    elif "path" in pspec:
                        findings.append(Finding("CRG007", "MEDIUM", cname, f"[patch.{reg_name}] shadows registry crate '{cname}' with local path"))

    if cargo_lock_text is not None:
        lock_data = tomllib.loads(cargo_lock_text)
        locked_names = set()
        for pkg in lock_data.get("package", []):
            pname = pkg.get("name", "")
            locked_names.add(pname)
            src = str(pkg.get("source", ""))
            if src.lower().startswith(("git+http://", "git+git://")):
                findings.append(Finding("CRG003", "CRITICAL", pname, f"Transitive Cargo.lock package '{pname}' uses insecure git source: {src}"))
            if src.startswith("registry+"):
                chk = str(pkg.get("checksum", "")).strip()
                if not SHA256_RE.match(chk):
                    findings.append(Finding("CRG008", "CRITICAL", pname, f"Registry package '{pname}' in Cargo.lock lacks valid 64-hex SHA-256 checksum"))
        for cname in sorted(declared_crates):
            if cname not in locked_names:
                findings.append(Finding("CRG009", "MEDIUM", cname, f"Declared dependency '{cname}' missing from Cargo.lock"))

    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit Cargo.toml and Cargo.lock supply-chain security")
    ap.add_argument("cargo_toml", type=pathlib.Path)
    ap.add_argument("--lock", type=pathlib.Path, default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    lock_text = None
    if args.lock is not None:
        if not args.lock.exists():
            print(f"ERROR: lockfile not found: {args.lock}", file=sys.stderr)
            return 2
        lock_text = args.lock.read_text(encoding="utf-8")
    findings = audit_cargo(args.cargo_toml.read_text(encoding="utf-8"), lock_text)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.crate}): {f.message}")
    return 1 if any(f.severity in {"CRITICAL", "HIGH"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
