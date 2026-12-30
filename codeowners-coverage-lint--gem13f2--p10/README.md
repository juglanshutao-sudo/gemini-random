# GitHub/GitLab CODEOWNERS Syntax, Shadowing & Coverage Linter

- **Project ID**: `codeowners-coverage-lint--gem13f2--p10`
- **Batch**: `20261230-gem-13f2` (`P10`)
- **Category**: `D` — 自动化与代码治理
- **Stage**: `V3` (`已完成`)
- **Independent Reviews**: `1`

## Overview

Zero-dependency CODEOWNERS static analyzer validating @user/@org/team/email syntax, rejecting unsupported negation/brace globs, detecting last-match-wins and directory-subsumption shadowing, and auditing repository file coverage with true gitignore * vs ** semantics.

## Real-Demand Evidence

Engineering teams maintaining monorepos frequently discover PR reviews bypassed or misrouted because a later broad CODEOWNERS rule silently shadows an earlier team rule or uses unsupported gitignore negation syntax.

## How to Run

```bash
python3 codeowners_lint.py --self-test
```

## V0–V3 Iteration Log

- **V0**: Verified 0% overlap against 192 historical projects; registered on `lab/coordination`.
- **V1**: Implemented `codeowners_lint.py` and passed initial syntax/unit tests.
- **V2**: Audited by 1 independent read-only subagent reviewer(s).
- **V3**: Replaced fnmatch with compiled gitignore-style regexes so single '*' never crosses '/' while '**' crosses directories, added structural directory-subsumption shadowing detection in OWN-004, and excluded invalid OWN-001 patterns from active rules.

## References

- [GitHub Docs — About Code Owners (Syntax & Last-Match-Wins)](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)
- [Git Documentation — gitignore(5) Pattern Format](https://git-scm.com/docs/gitignore)
- [GitLab Docs — CODEOWNERS Reference & Syntax Validation](https://docs.gitlab.com/ee/user/project/codeowners/)
