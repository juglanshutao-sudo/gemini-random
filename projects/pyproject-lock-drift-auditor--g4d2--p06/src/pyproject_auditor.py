#!/usr/bin/env python3
"""Python pyproject.toml / .python-version / lockfile Drift & Pinning Auditor CLI (V2)."""
from __future__ import annotations
import argparse
import json
import pathlib
import re
import tomllib
from typing import Any

DEP_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]+\])?\s*(.*)$")


def normalize_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_version_tuple(v: str) -> tuple[int, ...]:
    parts = re.findall(r"\d+", v)
    return tuple(int(p) for p in parts[:4]) if parts else (0,)


def satisfies_specifier(ver: str, spec: str) -> bool:
    vt = parse_version_tuple(ver)
    spec = spec.split(";", 1)[0].strip()
    for clause in [c.strip() for c in spec.split(",") if c.strip()]:
        m = re.match(r"^(~=|===|>=|<=|==|!=|>|<)\s*([0-9]+(?:\.[0-9]+)*)", clause)
        if not m:
            continue
        op, raw_target = m.group(1), m.group(2)
        target = parse_version_tuple(raw_target)
        mlen = max(len(vt), len(target))
        a = vt + (0,) * (mlen - len(vt))
        b = target + (0,) * (mlen - len(target))
        if op == "~=":
            # PEP 440 compatible release: >= V and < prefix+1
            if a < b:
                return False
            if len(target) >= 2:
                upper = list(target[:-1])
                upper[-1] += 1
                u_pad = tuple(upper) + (0,) * (mlen - len(upper))
                if a >= u_pad:
                    return False
        elif op == ">=" and not (a >= b): return False
        elif op == "<=" and not (a <= b): return False
        elif op == ">" and not (a > b): return False
        elif op == "<" and not (a < b): return False
        elif op in {"==", "==="} and not (a == b): return False
        elif op == "!=" and not (a != b): return False
    return True


def extract_pyproject_deps(data: dict[str, Any]) -> dict[str, list[tuple[str, str]]]:
    groups: dict[str, list[tuple[str, str]]] = {"runtime": []}
    proj = data.get("project") or {}
    for dep in proj.get("dependencies") or []:
        m = DEP_RE.match(dep)
        if m: groups["runtime"].append((normalize_name(m.group(1)), m.group(2).strip()))
    for extra, deps in (proj.get("optional-dependencies") or {}).items():
        groups[f"extra:{extra}"] = []
        for dep in deps or []:
            m = DEP_RE.match(dep)
            if m: groups[f"extra:{extra}"].append((normalize_name(m.group(1)), m.group(2).strip()))
    for grp, deps in (data.get("dependency-groups") or {}).items():
        groups[f"group:{grp}"] = []
        for dep in deps or []:
            if isinstance(dep, str):
                m = DEP_RE.match(dep)
                if m: groups[f"group:{grp}"].append((normalize_name(m.group(1)), m.group(2).strip()))
    return groups


def audit_project(project_dir: pathlib.Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    pp_path = project_dir / "pyproject.toml"
    if not pp_path.exists():
        return [{"rule": "PYP-MISSING", "severity": "error", "message": "pyproject.toml not found"}]

    pp = tomllib.loads(pp_path.read_text(encoding="utf-8"))
    req_py = (pp.get("project") or {}).get("requires-python", "")

    pv_path = project_dir / ".python-version"
    if pv_path.exists():
        pv_lines = [l.strip() for l in pv_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        if pv_lines:
            pinned_py = pv_lines[0]
            if req_py and not satisfies_specifier(pinned_py, req_py):
                findings.append({
                    "rule": "PY-VERSION-DRIFT", "severity": "error",
                    "message": f".python-version ({pinned_py}) violates pyproject.toml requires-python ({req_py})",
                })

    dep_groups = extract_pyproject_deps(pp)
    all_declared: dict[str, tuple[str, str]] = {}
    for gname, items in dep_groups.items():
        for pkg, spec in items:
            all_declared[pkg] = (spec, gname)
            if not spec:
                findings.append({
                    "rule": "DEP-UNPINNED", "severity": "warning",
                    "message": f"Dependency '{pkg}' in {gname} has no version specifier",
                })

    locked: dict[str, str] = {}
    uv_lock = project_dir / "uv.lock"
    req_txt = project_dir / "requirements.txt"
    if uv_lock.exists():
        ldata = tomllib.loads(uv_lock.read_text(encoding="utf-8"))
        lock_req_py = ldata.get("requires-python", "")
        if req_py and lock_req_py and req_py != lock_req_py:
            findings.append({
                "rule": "LOCK-PYTHON-MISMATCH", "severity": "error",
                "message": f"uv.lock requires-python ({lock_req_py}) differs from pyproject.toml ({req_py})",
            })
        for pkg in ldata.get("package") or []:
            if isinstance(pkg, dict) and pkg.get("name") and pkg.get("version"):
                locked[normalize_name(pkg["name"])] = str(pkg["version"])
    elif req_txt.exists():
        for line in req_txt.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].split(";", 1)[0].strip()
            if not line or line.startswith("-") or "@" in line:
                continue
            m = DEP_RE.match(line)
            if m and "==" in m.group(2):
                ver = m.group(2).split("==", 1)[1].strip().split()[0]
                locked[normalize_name(m.group(1))] = ver

    if locked:
        for pkg, (spec, gname) in all_declared.items():
            if pkg not in locked:
                findings.append({
                    "rule": "LOCK-MISSING-DEP", "severity": "error",
                    "message": f"Declared dependency '{pkg}' ({gname}) missing from lockfile",
                })
            elif spec and not satisfies_specifier(locked[pkg], spec):
                findings.append({
                    "rule": "LOCK-VERSION-DRIFT", "severity": "error",
                    "message": f"Locked '{pkg}=={locked[pkg]}' violates '{spec}' in {gname}",
                })
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Python pyproject.toml & lockfile drift auditor")
    parser.add_argument("project_dir")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    findings = audit_project(pathlib.Path(args.project_dir))
    if args.as_json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            print(f"[{f['severity'].upper()}] {f['rule']}: {f['message']}")
    return 1 if any(f["severity"] == "error" for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
