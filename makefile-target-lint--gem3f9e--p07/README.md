# Offline GNU Makefile Footgun, TAB-Separator & .PHONY Linter CLI (`makefile-target-lint--gem3f9e--p07`)

- **Batch**: `20261230-gem-3f9e` · **Slot**: `P07` · **Category**: `C`
- **Entrypoint**: `make_lint.py` · **Independent Reviews**: `1`

## Overview
Zero-dependency Python CLI catching classic GNU Makefile hazards: space-indented recipes (missing separator), undeclared .PHONY targets, dangerous unchecked rm -rf $(VAR)/ commands, and duplicate target recipes.

## Real-World Demand Evidence
Real-world engineering demand: Space-indented recipe errors, missing .PHONY declarations shadowing files, and unguarded rm -rf $(BUILD_DIR)/ deletions are perennial CI/CD failure modes in polyglot repositories using GNU Make.

## Independent Audit & V3 Iteration
Reviewer B caught 2 MAJOR bugs: .PHONY += triggered false-positive MK002 and MK003 missed quoted/split-flag rm -r -f "$(DIR)/foo", plus MK004 flagged valid prerequisite-only merging; all fixed in V3 with define/endef tracking and 3/3 regression tests.

## References
- [GNU Make Official Manual (Phony Targets & Recipe Syntax)](https://www.gnu.org/software/make/manual/make.html)
- [checkmake: Experimental Linter/Analyzer for Makefiles](https://github.com/mrtazz/checkmake)
- [ShellCheck: Static Analysis for Shell & Build Recipes](https://www.shellcheck.net/)
