"""Zero-dependency npm package.json & lockfile supply-chain / lifecycle-script auditor CLI."""

from __future__ import annotations
import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

POPULAR_PACKAGES = {
    "lodash", "express", "react", "axios", "chalk", "commander", "debug", "dotenv",
    "eslint", "jest", "moment", "next", "prettier", "typescript", "uuid", "webpack",
    "zod", "semver", "minimist", "cross-env", "colors", "node-fetch", "jsonwebtoken",
}

RISKY_LIFECYCLE_HOOKS = ("preinstall", "install", "postinstall", "prepare", "prepublish")
SUSPICIOUS_CMD_RE = re.compile(
    r"(curl\s+|wget\s+|powershell|bash\s+-c|sh\s+-c|eval\s*\(|base64\s+-d|nc\s+-e|/dev/tcp|http://)",
    re.IGNORECASE,
)


@dataclass
class Finding:
    rule_id: str
    severity: str
    location: str
    message: str


def _levenshtein(a: str, b: str) -> int:
    """Optimal String Alignment (Damerau-Levenshtein) distance catching adjacent transpositions."""
    la, lb = len(a), len(b)
    dp = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        dp[i][0] = i
    for j in range(lb + 1):
        dp[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                dp[i][j] = min(dp[i][j], dp[i - 2][j - 2] + 1)
    return dp[la][lb]


def audit_package_json(pkg: dict, lockfile: dict | None = None) -> list[Finding]:
    findings: list[Finding] = []
    scripts = pkg.get("scripts") or {}
    if isinstance(scripts, dict):
        for hook in RISKY_LIFECYCLE_HOOKS:
            cmd = scripts.get(hook)
            if isinstance(cmd, str) and cmd.strip():
                if SUSPICIOUS_CMD_RE.search(cmd):
                    findings.append(Finding("NPM001", "HIGH", f"scripts.{hook}", f"Suspicious network/shell payload in lifecycle hook '{hook}': {cmd}"))
                else:
                    findings.append(Finding("NPM002", "MEDIUM", f"scripts.{hook}", f"Lifecycle hook '{hook}' executes automatically on install/publish."))

    if not pkg.get("engines") and not pkg.get("packageManager"):
        findings.append(Finding("NPM003", "LOW", "root", "Missing 'engines' or 'packageManager' pin for reproducible builds."))

    for section in ("dependencies", "devDependencies", "optionalDependencies"):
        deps = pkg.get(section) or {}
        if not isinstance(deps, dict):
            continue
        for name, spec in deps.items():
            if not isinstance(spec, str):
                continue
            s = spec.strip()
            if s in ("*", "latest", "") or s.startswith(">="):
                findings.append(Finding("NPM004", "HIGH", f"{section}.{name}", f"Unbounded version range '{s}' risks silent supply-chain drift."))
            elif s.startswith(("http://", "git://", "git+http://")):
                findings.append(Finding("NPM005", "HIGH", f"{section}.{name}", f"Insecure non-HTTPS remote dependency URL '{s}'."))
            elif s.startswith(("^", "~")):
                findings.append(Finding("NPM006", "LOW", f"{section}.{name}", f"Floating semver range '{s}'; pin exact version or enforce lockfile CI."))
            base = name.split("/")[-1]
            if base not in POPULAR_PACKAGES and len(base) >= 4:
                for pop in POPULAR_PACKAGES:
                    if abs(len(base) - len(pop)) <= 1 and _levenshtein(base, pop) == 1:
                        findings.append(Finding("NPM007", "HIGH", f"{section}.{name}", f"Potential typosquatting dependency '{name}' (edit distance 1 from '{pop}')."))
                        break

    if isinstance(lockfile, dict):
        packages = lockfile.get("packages") or {}
        if isinstance(packages, dict):
            for path_key, meta in packages.items():
                if not path_key or not isinstance(meta, dict):
                    continue
                resolved = str(meta.get("resolved", ""))
                if resolved.startswith("http://"):
                    findings.append(Finding("NPM008", "HIGH", f"lockfile:{path_key}", f"Lockfile resolves over plaintext HTTP: {resolved}"))
                if resolved and not meta.get("integrity"):
                    findings.append(Finding("NPM009", "HIGH", f"lockfile:{path_key}", "Lockfile entry missing SRI 'integrity' hash."))
                if meta.get("hasInstallScript"):
                    findings.append(Finding("NPM010", "MEDIUM", f"lockfile:{path_key}", "Transitive package declares install script (hasInstallScript=true)."))
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit npm package.json and package-lock.json for supply-chain risks.")
    ap.add_argument("package_json", help="Path to package.json")
    ap.add_argument("--lockfile", help="Optional path to package-lock.json")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)
    pkg = json.loads(Path(args.package_json).read_text(encoding="utf-8"))
    lf = json.loads(Path(args.lockfile).read_text(encoding="utf-8")) if args.lockfile else None
    findings = audit_package_json(pkg, lf)
    if args.as_json:
        print(json.dumps([asdict(f) for f in findings], indent=2))
    else:
        for f in findings:
            print(f"[{f.severity}] {f.rule_id} ({f.location}): {f.message}")
    return 1 if any(f.severity == "HIGH" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
