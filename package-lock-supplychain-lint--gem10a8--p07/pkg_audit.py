#!/usr/bin/env python3
"""Offline package.json & package-lock.json Supply-Chain & Typosquatting Auditor CLI (V3)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

TOP_PACKAGES = [
    "lodash", "express", "react", "axios", "chalk", "moment",
    "webpack", "typescript", "eslint", "commander", "dotenv", "next",
]

LIFECYCLE_HOOKS = (
    "preinstall", "install", "postinstall", "prepare",
    "preprepare", "postprepare", "prepublish", "prepublishOnly",
    "prepack", "postpack",
)

SUSPICIOUS_CMD_RE = re.compile(
    r"(curl\s+|wget\s+|powershell|bash\s+-[lc]*c|sh\s+-[ec]*c|node\s+-e|"
    r"python3?\s+-c|eval\s*\(|\|\s*(?:ba)?sh|\b(?:nc|ncat|socat|certutil|bitsadmin)\b|"
    r"child_process|fetch\(|http\.get|base64\s+-d)",
    re.I,
)

UNPINNED_VERSIONS = {"*", "latest", "next", "x", "X", "", "canary", "alpha", "beta", "rc", ">=0.0.0", "^0.0.0"}
MUTABLE_REFS = {"main", "master", "head", "develop", "dev"}


def damerau_levenshtein(a: str, b: str) -> int:
    da, db = len(a), len(b)
    dp = [[0] * (db + 1) for _ in range(da + 1)]
    for i in range(da + 1):
        dp[i][0] = i
    for j in range(db + 1):
        dp[0][j] = j
    for i in range(1, da + 1):
        for j in range(1, db + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                dp[i][j] = min(dp[i][j], dp[i - 2][j - 2] + 1)
    return dp[da][db]


def audit_package_json(pkg: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    scripts = pkg.get("scripts") or {}
    if isinstance(scripts, dict):
        for hook in LIFECYCLE_HOOKS:
            cmd = str(scripts.get(hook, ""))
            if not cmd:
                continue
            if SUSPICIOUS_CMD_RE.search(cmd):
                findings.append({"rule": "PKG001", "severity": "CRITICAL", "pkg": f"scripts.{hook}", "msg": f"Suspicious lifecycle script: '{cmd[:80]}'"})
            elif hook in ("preinstall", "install", "postinstall"):
                findings.append({"rule": "PKG006", "severity": "MEDIUM", "pkg": f"scripts.{hook}", "msg": f"Lifecycle install hook present: '{cmd[:80]}'"})

    for section in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies"):
        deps = pkg.get(section) or {}
        if not isinstance(deps, dict):
            continue
        for name, ver in deps.items():
            v = str(ver).strip()
            v_low = v.lower()
            # Unpinned version specs
            if v in UNPINNED_VERSIONS or v_low in UNPINNED_VERSIONS:
                findings.append({"rule": "PKG002", "severity": "HIGH", "pkg": name, "msg": f"Unpinned version '{v}' in {section}."})
            # Insecure transport protocols
            if v_low.startswith(("http://", "git://", "ftp://")):
                findings.append({"rule": "PKG003", "severity": "CRITICAL", "pkg": name, "msg": f"Insecure non-TLS dependency URL '{v}'."})
            # Mutable Git/HTTPS refs
            if v_low.startswith(("git+", "git://", "github:", "https://")):
                if "#" not in v:
                    findings.append({"rule": "PKG004", "severity": "HIGH", "pkg": name, "msg": f"Unpinned Git/URL dependency '{v}' without commit SHA."})
                else:
                    ref = v.rsplit("#", 1)[1].strip().lower()
                    if ref in MUTABLE_REFS or len(ref) < 7:
                        findings.append({"rule": "PKG004", "severity": "HIGH", "pkg": name, "msg": f"Mutable Git ref '#{ref}' in '{v}' (pin to full commit SHA)."})
            # npm: alias check (inspect aliased target too)
            check_names = [name]
            if v_low.startswith("npm:"):
                alias_target = v[4:].split("@", 1)[0]
                if alias_target:
                    check_names.append(alias_target)
                    findings.append({"rule": "PKG010", "severity": "MEDIUM", "pkg": name, "msg": f"npm alias '{v}' redirects package resolution; verify target."})
            # Typosquatting check (skip scoped @org/pkg to avoid internal false positives unless unscoped alias)
            for cname in check_names:
                if cname.startswith("@"):
                    continue
                base = cname.lower()
                for top in TOP_PACKAGES:
                    if base != top and len(top) >= 5 and damerau_levenshtein(base, top) == 1:
                        findings.append({"rule": "PKG005", "severity": "CRITICAL", "pkg": cname, "msg": f"Potential typosquatting of popular package '{top}' (edit distance 1)."})
                        break
    return findings


def audit_package_lock(lock: dict[str, Any]) -> list[dict[str, Any]]:
    """Audit package-lock.json (v1/v2/v3) for missing integrity, insecure resolved URLs, and install scripts."""
    findings: list[dict[str, Any]] = []
    packages = lock.get("packages")
    if isinstance(packages, dict):
        for pkg_path, meta in packages.items():
            if not pkg_path or not isinstance(meta, dict):
                continue
            resolved = str(meta.get("resolved", ""))
            integrity = str(meta.get("integrity", ""))
            if resolved and not integrity:
                findings.append({"rule": "PKG007", "severity": "HIGH", "pkg": pkg_path, "msg": "Lockfile entry missing SRI 'integrity' hash."})
            if resolved.lower().startswith(("http://", "git://")):
                findings.append({"rule": "PKG008", "severity": "CRITICAL", "pkg": pkg_path, "msg": f"Insecure lockfile resolved URL '{resolved}'."})
            if meta.get("hasInstallScript") is True:
                findings.append({"rule": "PKG009", "severity": "MEDIUM", "pkg": pkg_path, "msg": "Transitive lockfile package declares hasInstallScript=true."})
    return findings


def audit_manifest(data: dict[str, Any]) -> list[dict[str, Any]]:
    if "lockfileVersion" in data or "packages" in data:
        return audit_package_lock(data)
    return audit_package_json(data)


def self_test() -> int:
    bad_pkg = {
        "name": "demo",
        "scripts": {"postinstall": "python3 -c 'import urllib.request'"},
        "dependencies": {
            "lodahs": "^4.17.21",
            "evil": "latest",
            "plain": "git://github.com/org/repo.git#main",
            "react": "npm:reakt@1.0.0",
        },
    }
    bad_lock = {
        "name": "demo",
        "lockfileVersion": 3,
        "packages": {
            "": {"name": "demo"},
            "node_modules/sketchy": {"version": "1.0.0", "resolved": "http://evil.registry/sketchy.tgz", "hasInstallScript": True},
        },
    }
    good_pkg = {
        "name": "clean-app",
        "scripts": {"test": "vitest run"},
        "dependencies": {"lodash": "4.17.21", "@myorg/reakt": "1.0.0"},
    }
    r_bad = {f["rule"] for f in audit_manifest(bad_pkg)}
    r_lock = {f["rule"] for f in audit_manifest(bad_lock)}
    r_good = audit_manifest(good_pkg)
    assert {"PKG001", "PKG002", "PKG003", "PKG004", "PKG005", "PKG010"}.issubset(r_bad), f"Missing pkg rules: {r_bad}"
    assert {"PKG007", "PKG008", "PKG009"}.issubset(r_lock), f"Missing lock rules: {r_lock}"
    assert len(r_good) == 0, f"Unexpected findings on clean pkg: {r_good}"
    print("pkg_audit self-test: 3/3 PASS (package.json + package-lock.json + scoped non-FP)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline package.json & package-lock.json Supply-Chain Auditor")
    ap.add_argument("manifest_file", nargs="?", help="Path to package.json or package-lock.json")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.manifest_file:
        ap.print_help()
        return 2
    try:
        data = json.loads(Path(args.manifest_file).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    findings = audit_manifest(data)
    if args.json:
        print(json.dumps({"findings": findings, "count": len(findings)}, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity']}] {f['rule']} ({f['pkg']}): {f['msg']}")
        if not findings:
            print("OK: 0 findings.")
    return 1 if any(f["severity"] in ("CRITICAL", "HIGH") for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
