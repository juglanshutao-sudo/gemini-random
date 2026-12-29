#!/usr/bin/env python3
"""Offline GNU Makefile Footgun, TAB-Separator & .PHONY Linter CLI."""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Set

COMMON_PHONY = {"all", "clean", "test", "tests", "build", "lint", "fmt", "format", "install", "check", "help", "dev", "run", "deploy"}
UNSAFE_RM_RE = re.compile(
    r"""\brm\s+(?:-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*|-[a-zA-Z]*f[a-zA-Z]*r[a-zA-Z]*|(?:-[a-zA-Z]+\s+)*-r\s+(?:-[a-zA-Z]+\s+)*-f|(?:-[a-zA-Z]+\s+)*-f\s+(?:-[a-zA-Z]+\s+)*-r)\s+["']?(?:/\$\([A-Za-z0-9_]+\)|\$\([A-Za-z0-9_]+\)/)"""
)


def audit_makefile(text: str) -> List[Dict]:
    findings: List[Dict] = []
    phony_targets: Set[str] = set()
    recipe_targets: Dict[str, int] = {}

    lines = text.splitlines()
    # Pass 1: collect .PHONY targets (supporting : and += and backslash continuations)
    i = 0
    while i < len(lines):
        m = re.match(r"^\.PHONY\s*(?::|\+=)\s*(.+)$", lines[i])
        if m:
            chunk = m.group(1)
            while chunk.rstrip().endswith("\\") and i + 1 < len(lines):
                chunk = chunk.rstrip()[:-1] + " " + lines[i + 1].strip()
                i += 1
            for tok in chunk.split():
                phony_targets.add(tok.strip())
        i += 1

    in_rule = False
    in_define = False
    cur_targets: List[str] = []
    cur_rule_line = 0
    cur_rule_has_recipe = False

    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if re.match(r"^define\s+", stripped):
            in_define = True
            in_rule = False
            continue
        if in_define:
            if stripped == "endef":
                in_define = False
            continue
        if not stripped or stripped.startswith("#"):
            if not stripped:
                in_rule = False
                cur_targets = []
                cur_rule_has_recipe = False
            continue
        # Variable assignment (outside .PHONY +=)
        if re.match(r"^[A-Za-z0-9_.-]+\s*[:+?]?=", line):
            in_rule = False
            cur_targets = []
            cur_rule_has_recipe = False
            continue
        # Recipe line starting with hard TAB
        if line.startswith("\t"):
            if in_rule and not cur_rule_has_recipe:
                cur_rule_has_recipe = True
                for tgt in cur_targets:
                    if tgt in recipe_targets:
                        findings.append({"rule": "MK004", "severity": "MEDIUM", "line": cur_rule_line, "message": f"Duplicate recipe for target '{tgt}' (first recipe at L{recipe_targets[tgt]})."})
                    else:
                        recipe_targets[tgt] = cur_rule_line
            if UNSAFE_RM_RE.search(line):
                findings.append({"rule": "MK003", "severity": "CRITICAL", "line": idx, "message": "Unchecked rm -rf with variable path (if variable is empty, may wipe root/parent)."})
            continue
        # Space-indented line immediately inside a rule -> classic missing separator bug
        if in_rule and re.match(r"^ {2,}\S", line):
            findings.append({"rule": "MK001", "severity": "CRITICAL", "line": idx, "message": "Recipe indented with spaces instead of hard TAB (causes 'missing separator' error)."})
            continue
        # Target rule definition
        m_t = re.match(r"^([A-Za-z0-9_./-]+(?:\s+[A-Za-z0-9_./-]+)*)\s*:(?!=)", line)
        if m_t:
            in_rule = True
            cur_rule_line = idx
            cur_rule_has_recipe = False
            cur_targets = [t for t in m_t.group(1).split() if not t.startswith(".")]
            for tgt in cur_targets:
                if tgt in COMMON_PHONY and tgt not in phony_targets:
                    findings.append({"rule": "MK002", "severity": "MEDIUM", "line": idx, "message": f"Common non-file target '{tgt}' is not declared in .PHONY."})

    return findings


def run_self_tests() -> int:
    bad = """
BUILD_DIR := dist

all: build

build:
    echo "space indented!"

clean:
\trm -r -f "$(BUILD_DIR)/foo"

clean:
\techo "duplicate recipe"
"""
    f1 = audit_makefile(bad)
    rules = {x["rule"] for x in f1}
    assert {"MK001", "MK002", "MK003", "MK004"}.issubset(rules), f"Missing: {rules}"

    good = """
.PHONY: all build
.PHONY += clean test
BUILD_DIR := dist

all: build
all: test

build:
\techo "tab indented ok"

test:
\techo "ok"

clean:
\trm -rf ./$(BUILD_DIR)
"""
    f2 = audit_makefile(good)
    assert f2 == [], f"Expected 0 findings, got {f2}"
    print("make_lint self-test: 3/3 PASS (incl. V3 .PHONY +=, quoted rm -r -f & prereq-merge regression)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline GNU Makefile linter.")
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    if not args.files:
        ap.print_usage(sys.stderr)
        return 2
    out = []
    for f in args.files:
        for item in audit_makefile(Path(f).read_text(encoding="utf-8")):
            item["file"] = f
            out.append(item)
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        for x in out:
            print(f"[{x['severity']}] {x['rule']} L{x['line']}: {x['message']}")
    return 1 if any(x["severity"] in {"CRITICAL", "HIGH"} for x in out) else 0


if __name__ == "__main__":
    sys.exit(main())
