#!/usr/bin/env python3
"""Python pyproject.toml Packaging & Dependency Hygiene Auditor CLI (V3 hardened, PEP 508/621 aware)."""
import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def parse_pep508(dep: str) -> Tuple[Optional[str], str, str, bool]:
    """Return (normalized_pkg, version_spec, marker, is_direct_url)."""
    req_part, _, marker = dep.partition(";")
    marker = marker.strip()
    m = re.match(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)(\[[^\]]+\])?(.*)$", req_part.strip())
    if not m:
        return None, "", marker, False
    pkg = re.sub(r"[-_.]+", "-", m.group(1)).lower()
    rest = m.group(3).strip()
    if rest.startswith("@"):
        return pkg, rest, marker, True
    return pkg, rest, marker, False


def audit_pyproject(text: str) -> List[Dict]:
    findings: List[Dict] = []
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return [{"rule": "PYP000", "severity": "CRITICAL", "message": f"Invalid TOML syntax: {exc}"}]

    if "build-system" not in data:
        findings.append({"rule": "PYP001", "severity": "HIGH", "message": "Missing [build-system] table (PEP 517/518 builds fall back to legacy setuptools)."})
    else:
        bs = data["build-system"]
        if not bs.get("requires") or not bs.get("build-backend"):
            findings.append({"rule": "PYP001", "severity": "HIGH", "message": "[build-system] must define both 'requires' and 'build-backend'."})

    has_pep621 = "project" in data
    has_poetry = "poetry" in (data.get("tool") or {})
    if has_pep621 and has_poetry:
        p_deps = data["project"].get("dependencies")
        t_deps = data["tool"]["poetry"].get("dependencies")
        if p_deps and t_deps:
            findings.append({"rule": "PYP002", "severity": "HIGH", "message": "Dual dependency definitions in [project.dependencies] and [tool.poetry.dependencies] risk drift."})

    if not has_pep621:
        if not has_poetry:
            findings.append({"rule": "PYP003", "severity": "MEDIUM", "message": "Missing [project] metadata table (PEP 621)."})
        return findings

    proj = data["project"]
    dynamic_fields = proj.get("dynamic") or []
    if "name" in dynamic_fields:
        findings.append({"rule": "PYP003", "severity": "HIGH", "message": "PEP 621 violation: 'name' cannot be listed in [project].dynamic."})
    for df in dynamic_fields:
        if df in proj and df != "dynamic":
            findings.append({"rule": "PYP003", "severity": "HIGH", "message": f"PEP 621 violation: field '{df}' is defined both statically and in [project].dynamic."})
    for req_field in ("name", "version"):
        if req_field not in proj and req_field not in dynamic_fields:
            findings.append({"rule": "PYP003", "severity": "HIGH", "message": f"Missing required [project].{req_field} (not listed in dynamic)."})
    if "requires-python" not in proj and "requires-python" not in dynamic_fields:
        findings.append({"rule": "PYP004", "severity": "MEDIUM", "message": "Missing [project].requires-python floor (e.g. '>=3.10')."})
    if "license" not in proj and "license" not in dynamic_fields:
        findings.append({"rule": "PYP005", "severity": "LOW", "message": "Missing [project].license metadata."})

    deps = proj.get("dependencies") or []
    seen_main_keys: Dict[Tuple[str, str], str] = {}
    seen_main_pkgs = set()
    for dep in deps:
        if not isinstance(dep, str):
            continue
        pkg, spec_part, marker, is_url = parse_pep508(dep)
        if pkg is None:
            findings.append({"rule": "PYP010", "severity": "HIGH", "message": f"Malformed PEP 508 dependency string: '{dep}'."})
            continue
        key = (pkg, marker)
        if key in seen_main_keys:
            findings.append({"rule": "PYP006", "severity": "HIGH", "message": f"Duplicate dependency '{pkg}' in [project.dependencies]."})
        seen_main_keys[key] = dep
        seen_main_pkgs.add(pkg)
        if is_url:
            continue
        if not spec_part or not re.search(r"[<>=~]", spec_part):
            findings.append({"rule": "PYP007", "severity": "MEDIUM", "message": f"Unconstrained dependency '{dep}' has no version specifier."})
        elif "==" in spec_part and "*" not in spec_part:
            findings.append({"rule": "PYP008", "severity": "LOW", "message": f"Exact pin '{dep}' in library [project.dependencies] may cause resolver conflicts."})

    opt = proj.get("optional-dependencies") or {}
    for group, gdeps in opt.items():
        if not isinstance(gdeps, list):
            continue
        gseen = set()
        for dep in gdeps:
            if not isinstance(dep, str):
                continue
            pkg, _, marker, _ = parse_pep508(dep)
            if pkg is None:
                findings.append({"rule": "PYP010", "severity": "HIGH", "message": f"Malformed PEP 508 dependency string in '{group}': '{dep}'."})
                continue
            gkey = (pkg, marker)
            if gkey in gseen:
                findings.append({"rule": "PYP006", "severity": "MEDIUM", "message": f"Duplicate dependency '{pkg}' in optional group '{group}'."})
            gseen.add(gkey)
            if pkg in seen_main_pkgs:
                findings.append({"rule": "PYP009", "severity": "LOW", "message": f"Optional group '{group}' re-declares main dependency '{pkg}'."})

    return findings


def run_self_tests() -> int:
    bad = """
[project]
name = "demo-pkg"
version = "1.0.0"
dynamic = ["name", "version"]
dependencies = [
  "requests",
  "Requests>=2.31",
  "numpy==1.26.4",
  "@bad",
]
[project.optional-dependencies]
dev = ["requests>=2.30"]
[tool.poetry.dependencies]
python = "^3.11"
"""
    f1 = audit_pyproject(bad)
    rules = {f["rule"] for f in f1}
    assert {"PYP001", "PYP002", "PYP003", "PYP004", "PYP006", "PYP007", "PYP008", "PYP009", "PYP010"}.issubset(rules), f"Missing: {rules}"

    # V3 regression: PEP 508 markers & direct URLs must NOT trigger false PYP006/007/008
    good = """
[build-system]
requires = ["hatchling>=1.21"]
build-backend = "hatchling.build"

[project]
name = "clean-lib"
version = "0.2.0"
requires-python = ">=3.10"
license = { text = "MIT" }
dependencies = [
  "httpx>=0.27,<1.0; python_version == '3.11'",
  "numpy>=1.24,<2.0; python_version < '3.12'",
  "numpy>=2.0; python_version >= '3.12'",
  "custompkg @ https://example.com/custompkg-1.0.whl",
]
[project.optional-dependencies]
dev = ["pytest>=8.0"]
"""
    f2 = audit_pyproject(good)
    assert len(f2) == 0, f"Expected 0 findings, got {f2}"
    print("pyproject_audit self-test: 3/3 PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit Python pyproject.toml packaging & dependency hygiene.")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    out = []
    for f in args.files:
        for item in audit_pyproject(Path(f).read_text(encoding="utf-8")):
            item["file"] = f
            out.append(item)
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        for item in out:
            print(f"[{item['severity']}] {item['rule']}: {item['message']}")
    return 1 if any(x["severity"] in {"CRITICAL", "HIGH"} for x in out) else 0


if __name__ == "__main__":
    sys.exit(main())
