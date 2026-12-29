# Offline .gitignore & .editorconfig Repository Hygiene Auditor CLI

- **Project ID**: `editorconfig-gitignore-lint--gem2a4c--p07`
- **Batch**: `20261230-gem-2a4c` (`P07`, Category `C`)
- **Entrypoint**: `repo_hygiene_lint.py`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Zero-dependency CLI auditing .gitignore (duplicate rules, sensitive secret negations, missing .env/key ignores, trailing spaces) and .editorconfig (root=true preamble, Makefile TAB enforcement, valid indent/EOL values).

## Real Demand Evidence
Cross-platform teams frequently commit .env secrets via broken negation rules or break GNU Make builds when .editorconfig sets indent_style = space for Makefiles.

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer B flagged narrow GIT002 negation patterns, GIT004 passing when only .env.local was ignored, false-positive ED006 on [Makefile.md], and brittle filename dispatch.
- **V3**: Broadened GIT002 regex to cover !.env.local/!/.env/!id_ed25519/!*.p12, required base .env or **/.env for GIT004, tightened Makefile regex for ED006, and passed 4/4 self-tests.

## Authoritative References
- [Git gitignore(5) Documentation](https://git-scm.com/docs/gitignore)
- [EditorConfig Specification](https://spec.editorconfig.org/)
- [GitHub Official gitignore Templates](https://github.com/github/gitignore)
