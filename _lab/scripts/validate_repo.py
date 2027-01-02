#!/usr/bin/env python3
"""Automated repository compliance validator across root and projects/ schemas."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]


def main():
    errors = []
    project_files = []
    for pf in sorted(ROOT.rglob("project.json")):
        rel_parts = pf.relative_to(ROOT).parts
        if any(part.startswith(".") or part == "_lab" for part in rel_parts):
            continue
        project_files.append(pf)

    for pf in project_files:
        pdir = pf.parent
        rel = pdir.relative_to(ROOT).as_posix()
        if (pdir / ".git").exists():
            errors.append(f"{rel}: forbidden nested .git directory")
        try:
            p = json.loads(pf.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{rel}: invalid project.json ({exc})")
            continue

        for req in ["slot", "batch_id"]:
            if not p.get(req):
                errors.append(f"{rel}: missing required key '{req}' in project.json")
        if not (p.get("name") or p.get("title") or p.get("slug")):
            errors.append(f"{rel}: missing project name/title/slug in project.json")
        if not (p.get("category") or p.get("domain")):
            errors.append(f"{rel}: missing category/domain in project.json")
        if not (p.get("status") or p.get("stage") or p.get("current_stage")):
            errors.append(f"{rel}: missing status/stage in project.json")
        if not (pdir / "README.md").exists():
            errors.append(f"{rel}: missing README.md")

        # Strict local-schema checks
        if "iterations" in p or p.get("status") == "已完成":
            refs = p.get("references", [])
            if len(refs) < 3:
                errors.append(f"{rel}: requires >= 3 references, found {len(refs)}")
            iters = [it.get("stage") for it in p.get("iterations", [])]
            for st in ["V0", "V1", "V2", "V3"]:
                if st not in iters:
                    errors.append(f"{rel}: marked 已完成 but missing iteration {st}")
            min_rev = 3 if p.get("is_exploratory") else 1
            if p.get("independent_review_count", 0) < min_rev:
                errors.append(
                    f"{rel}: requires >= {min_rev} independent reviews, found {p.get('independent_review_count', 0)}"
                )

    print(f"Validated {len(project_files)} projects: {len(errors)} errors.")
    for e in errors[:50]:
        print("ERROR:", e)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
