#!/usr/bin/env python3
"""Zero-dependency npm package.json & package-lock.json Supply-Chain Auditor (P10).

Audits npm manifests and lockfiles (v1 nested dependencies + v2/v3 packages) for supply-chain risks:
NPM-001: Missing or malformed Subresource Integrity ('integrity') hash in lockfile package entry
NPM-002: Insecure plaintext 'http://', 'ftp://', 'git://', or 'git+http://' resolved/dependency URL
NPM-003: Unpinned wildcard ('*', 'x', '>=0.0.0') or mutable tag ('latest', 'next', 'canary', 'beta', 'rc')
NPM-004: Lifecycle install/publish hook scripts ('preinstall', 'install', 'postinstall', 'preuninstall', 'postuninstall', 'preprepare', 'prepare', 'postprepare', 'prepublishOnly')
NPM-005: Weak SHA-1 integrity hash instead of SHA-384/SHA-512
NPM-006: Direct git/github dependency without 40-char commit SHA pin
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SHA40_RE = re.compile(r"#[0-9a-fA-F]{40}$")
VALID_STRONG_SRI_RE = re.compile(r"^sha(384|512)-[A-Za-z0-9+/]+=*$")
GITHUB_SHORTHAND_RE = re.compile(r"^[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+(?:#.*)?$")
UNPINNED_TAGS = {"*", "x", "x.x", "x.x.x", ">=0.0.0", "latest", "next", "canary", "beta", "rc", ""}
LIFECYCLE_HOOKS = (
    "preinstall",
    "install",
    "postinstall",
    "preuninstall",
    "postuninstall",
    "preprepare",
    "prepare",
    "postprepare",
    "prepublishOnly",
)


def audit_npm_json(doc: Any) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, sev: str, pkg: str, msg: str) -> None:
        findings.append({"rule": rule, "severity": sev, "package": pkg, "message": msg})

    def audit_lock_entry(path_key: str, meta: dict[str, Any]) -> None:
        resolved = str(meta.get("resolved", "")).strip()
        integrity = str(meta.get("integrity", "")).strip()
        if resolved:
            rl = resolved.lower()
            if rl.startswith(("http://", "ftp://", "git://", "git+http://")):
                add("NPM-002", "CRITICAL", path_key, f"Insecure resolved URL '{resolved}'.")
            if not integrity:
                add("NPM-001", "HIGH", path_key, f"Lockfile entry '{path_key}' has 'resolved' URL but missing 'integrity' SRI hash.")
            elif integrity.startswith("sha1-"):
                add("NPM-005", "MEDIUM", path_key, f"Lockfile entry '{path_key}' uses weak SHA-1 integrity hash; upgrade to sha512-.")
            elif not VALID_STRONG_SRI_RE.match(integrity):
                add("NPM-001", "HIGH", path_key, f"Lockfile entry '{path_key}' has malformed or non-SHA384/512 SRI hash '{integrity}'.")
        if meta.get("hasInstallScript") is True:
            add("NPM-004", "MEDIUM", path_key, f"Transitive package '{path_key}' declares an install lifecycle script.")
        # Recurse into lockfile v1 nested dependencies
        nested = meta.get("dependencies")
        if isinstance(nested, dict):
            for child_name, child_meta in nested.items():
                if isinstance(child_meta, dict):
                    audit_lock_entry(f"{path_key}>{child_name}", child_meta)

    if not isinstance(doc, dict):
        add("NPM-001", "HIGH", "<root>", "Manifest/lockfile root must be a JSON object.")
        return findings

    # 1. Audit package.json scripts
    scripts = doc.get("scripts")
    if isinstance(scripts, dict):
        for hook in LIFECYCLE_HOOKS:
            if hook in scripts and str(scripts[hook]).strip():
                add("NPM-004", "MEDIUM", "<root>", f"Lifecycle script '{hook}' executes automatically: {scripts[hook]}")

    # 2. Audit package.json dependencies OR lockfile v1 top-level dependencies
    for dep_sec in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        deps = doc.get(dep_sec)
        if not isinstance(deps, dict):
            continue
        for name, spec in deps.items():
            if isinstance(spec, dict):
                # Lockfile v1 entry
                audit_lock_entry(name, spec)
                continue
            s = str(spec).strip()
            sl = s.lower()
            if sl in UNPINNED_TAGS:
                add("NPM-003", "HIGH", name, f"Unpinned wildcard/tag dependency '{name}': '{s}' in {dep_sec}.")
            if sl.startswith(("http://", "ftp://", "git://", "git+http://")):
                add("NPM-002", "CRITICAL", name, f"Insecure plaintext dependency URL for '{name}': '{s}'.")
            is_git_ref = (
                sl.startswith(("git+https://", "git+ssh://", "github:"))
                or bool(GITHUB_SHORTHAND_RE.match(s))
            )
            if is_git_ref and not SHA40_RE.search(s):
                add("NPM-006", "HIGH", name, f"Git/GitHub dependency '{name}' is not pinned to a 40-char commit SHA: '{s}'.")

    # 3. Audit package-lock.json v2/v3 'packages' map
    packages = doc.get("packages")
    if isinstance(packages, dict):
        for path_key, meta in packages.items():
            if not path_key or not isinstance(meta, dict):
                continue
            audit_lock_entry(path_key, meta)

    return findings


def self_test() -> int:
    bad = {
        "name": "demo-app",
        "scripts": {"postinstall": "node fetch-bin.js", "prepublishOnly": "sh build.sh"},
        "dependencies": {
            "bad-wild": "canary",
            "bad-http": "ftp://evil.local/pkg.tgz",
            "bad-git": "org/repo#main",
            "v1-nested-parent": {
                "resolved": "https://registry.npmjs.org/p/-/p-1.0.0.tgz",
                "integrity": "sha512-BAD!HASH",
                "dependencies": {
                    "v1-child": {
                        "resolved": "http://insecure.local/c.tgz",
                    }
                },
            },
        },
        "peerDependencies": {"loose-peer": ">=0.0.0"},
        "packages": {
            "node_modules/no-sri": {"resolved": "https://registry.npmjs.org/no-sri/-/no-sri-1.0.0.tgz"},
            "node_modules/weak-sha1": {
                "resolved": "https://registry.npmjs.org/weak/-/weak-1.0.0.tgz",
                "integrity": "sha1-abcdef123456",
            },
        },
    }
    f_bad = audit_npm_json(bad)
    rules = {x["rule"] for x in f_bad}
    assert {"NPM-001", "NPM-002", "NPM-003", "NPM-004", "NPM-005", "NPM-006"}.issubset(rules), f"Missing: {rules}"
    assert any(x["package"] == "v1-nested-parent>v1-child" for x in f_bad), "Missed recursive lockfile v1 child!"

    good = {
        "name": "clean-app",
        "scripts": {"test": "node --test"},
        "dependencies": {
            "lodash": "4.17.21",
            "pinned-git": "git+https://github.com/org/repo.git#0123456789abcdef0123456789abcdef01234567",
        },
        "packages": {
            "": {"name": "clean-app"},
            "node_modules/lodash": {
                "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz",
                "integrity": "sha512-v2kDEe57lecTulaDIuNTPy3Ry4gLGJ6Z1O3vE1krgXZNrsQ+LFTGHVxVjcXPs17LhbZVGedAJv8XZ1tvj5FvSg==",
            },
        },
    }
    f_good = audit_npm_json(good)
    assert len(f_good) == 0, f"Expected 0 findings, got {f_good}"
    print("npm_supply_lint self-test: 2/2 PASS (all 6 rules incl. v1 recursion, strict SRI, peerDeps & GitHub shorthand; clean = 0)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="npm Supply-Chain & Lockfile Integrity Auditor")
    ap.add_argument("file", nargs="?", help="Path to package.json or package-lock.json")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.file:
        ap.error("Provide a JSON path or --self-test")
    try:
        doc = json.loads(Path(args.file).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": f"Failed to read/parse JSON: {exc}"}), file=sys.stderr)
        return 2
    res = audit_npm_json(doc)
    print(json.dumps({"findings": res, "count": len(res)}, indent=2))
    return 1 if any(x["severity"] in ("HIGH", "CRITICAL") for x in res) else 0


if __name__ == "__main__":
    raise SystemExit(main())
