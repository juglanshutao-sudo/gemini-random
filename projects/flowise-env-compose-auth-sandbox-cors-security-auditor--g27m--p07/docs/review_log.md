# Security Red-Team Review & V2 Remediation Log (P07)

- **Reviewer**: R4b (Independent Security Red-Team).
- **V2 Remediations**: Expanded `FLOW-004` to audit both `TOOL_FUNCTION_EXTERNAL_DEP` and `TOOL_FUNCTION_BUILTIN_DEP` (`fs`/`os`/`vm`/`playwright`/`puppeteer`/`child_process`/`*`), fixed `FLOW-005` comma-split wildcard CORS check, added `FLOW-006` public port 3000 check, plus all shared Compose/env parser & escape fixes.
