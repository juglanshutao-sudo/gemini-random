#!/usr/bin/env python3
"""Automated repository compliance validator per Section 15."""
import glob
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def main():
    errors = []
    project_files = sorted(glob.glob(os.path.join(REPO, "*", "project.json")))
    for pf in project_files:
        pdir = os.path.dirname(pf)
        rel = os.path.basename(pdir)
        if os.path.exists(os.path.join(pdir, ".git")):
            errors.append(f"{rel}: forbidden nested .git directory")
        with open(pf, "r", encoding="utf-8") as f:
            p = json.load(f)
        for req in ["slot", "project_id", "batch_id", "name", "category", "status", "references", "iterations"]:
            if req not in p:
                errors.append(f"{rel}: missing required key '{req}' in project.json")
        refs = p.get("references", [])
        if len(refs) < 3:
            errors.append(f"{rel}: requires >= 3 references, found {len(refs)}")
        if p.get("status") == "已完成":
            iters = [it.get("stage") for it in p.get("iterations", [])]
            for st in ["V0", "V1", "V2", "V3"]:
                if st not in iters:
                    errors.append(f"{rel}: marked 已完成 but missing iteration {st}")
            min_rev = 3 if p.get("is_exploratory") else 1
            if p.get("independent_review_count", 0) < min_rev:
                errors.append(
                    f"{rel}: requires >= {min_rev} independent reviews, found {p.get('independent_review_count', 0)}"
                )
            if not os.path.exists(os.path.join(pdir, "README.md")):
                errors.append(f"{rel}: missing README.md")
    print(f"Validated {len(project_files)} projects: {len(errors)} errors.")
    for e in errors:
        print("ERROR:", e)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
