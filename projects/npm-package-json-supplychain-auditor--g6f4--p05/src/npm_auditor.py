"""Zero-dependency npm package.json & lockfile supply-chain auditor CLI (V2)."""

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

RISKY_LIFECYCLE_HOOKS = (
    "preinstall", "install", "postinstall", "prepare", "prepublish", "prepublishOnly",
    "preuninstall", "uninstall", "postuninstall", "prepack", "postpack",
)
SUSPICIOUS_CMD_RE = re.compile(
    r"(curl\s+|wget\s+|powershell|bash\s+-c|sh\s+-c|/bin/(ba)?sh|node\s+-e|python3?\s+-c|perl\s+-e|"
    r"eval\s*\(|base64\s+(-d|--decode)|ncat|socat|netcat|nc\s+-e|/dev/tcp|child_process|execSync|fetch\s*\(|https?://)",
    re.IGNORECASE,
)


@dataclass
class Finding:
    rule_id: str
    severity: str
    location: str
    message: str


def _damerau_levenshtein(a: str, b: str) -> int:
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


def _check_typosquat(name: str, location: str, findings: list[Finding]) -> None:
    if name.startswith("@"):
        return  # avoid false positives on scoped internal packages
    norm = name.lower()
    if norm not in POPULAR_PACKAGES and len(norm) >= 4:
        for pop in POPULAR_PACKAGES:
            if abs(len(norm) - len(pop)) <= 1 and _damerau_levenshtein(norm, pop) == 1:
                findings.append(Finding("NPM007", "HIGH", location, f"Potential typosquatting dependency '{name}' (edit distance 1 from '{pop}')."))
                return


def _walk_lockfile_v1(deps: dict, prefix: str, findings: list[Finding]) -> None:
    for name, meta in deps.items():
        if not isinstance(meta, dict):
            continue
        loc = f"lockfile_v1:{prefix}{name}"
        raw_res = meta.get("resolved")
        if isinstance(raw_res, str) and raw_res:
            if raw_res.startswith("http://"):
                findings.append(Finding("NPM008", "HIGH", loc, f"Lockfile resolves over plaintext HTTP: {raw_res}"))
            if not meta.get("integrity"):
                findings.append(Finding("NPM009", "HIGH", loc, "Lockfile entry missing SRI 'integrity' hash."))
        if isinstance(meta.get("dependencies"), dict):
            _walk_lockfile_v1(meta["dependencies"], f"{prefix}{name}/", findings)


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
                    findings.append(Finding("NPM002", "MEDIUM", f"scripts.{hook}", f"Lifecycle hook '{hook}' executes automatically."))

    if not pkg.get("engines") and not pkg.get("packageManager"):
        findings.append(Finding("NPM003", "LOW", "root", "Missing 'engines' or 'packageManager' pin for reproducible builds."))

    for section in ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies", "overrides", "resolutions"):
        deps = pkg.get(section) or {}
        if not isinstance(deps, dict):
            continue
        for name, spec in deps.items():
            if not isinstance(spec, str):
                continue
            s = spec.strip()
            sl = s.lower()
            loc = f"{section}.{name}"
            if sl in ("*", "latest", "", "x", "*.*.*") or sl.startswith(">") or "|| *" in sl:
                findings.append(Finding("NPM004", "HIGH", loc, f"Unbounded version range '{s}' risks silent supply-chain drift."))
            elif sl.startswith(("http://", "git://", "git+http://", "file:", "link:", "github:", "gitlab:")):
                findings.append(Finding("NPM005", "HIGH", loc, f"Mutable or insecure remote/local dependency spec '{s}'."))
            elif sl.startswith("npm:"):
                aliased = s[4:].rsplit("@", 1)[0]
                findings.append(Finding("NPM011", "MEDIUM", loc, f"npm alias redirection '{name}' -> '{s}'."))
                _check_typosquat(aliased, loc, findings)
            elif s.startswith(("^", "~")):
                findings.append(Finding("NPM006", "LOW", loc, f"Floating semver range '{s}'; pin exact version or enforce lockfile CI."))
            _check_typosquat(name, loc, findings)

    if isinstance(lockfile, dict):
        packages = lockfile.get("packages")
        if isinstance(packages, dict):
            for path_key, meta in packages.items():
                if not path_key or not isinstance(meta, dict):
                    continue
                if meta.get("link") is True:
                    continue
                raw_res = meta.get("resolved")
                if isinstance(raw_res, str) and raw_res:
                    if raw_res.startswith("http://"):
                        findings.append(Finding("NPM008", "HIGH", f"lockfile:{path_key}", f"Lockfile resolves over plaintext HTTP: {raw_res}"))
                    if not meta.get("integrity"):
                        findings.append(Finding("NPM009", "HIGH", f"lockfile:{path_key}", "Lockfile entry missing SRI 'integrity' hash."))
                if meta.get("hasInstallScript"):
                    findings.append(Finding("NPM010", "MEDIUM", f"lockfile:{path_key}", "Transitive package declares install script (hasInstallScript=true)."))
        elif isinstance(lockfile.get("dependencies"), dict):
            _walk_lockfile_v1(lockfile["dependencies"], "", findings)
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
