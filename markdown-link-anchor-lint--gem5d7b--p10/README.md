# Markdown Internal Link, Heading Anchor & Code-Fence Linter CLI (`markdown-link-anchor-lint--gem5d7b--p10`)

- **Batch**: `20261230-gem-5d7b` | **Slot**: `P10` | **Category**: `D`
- **Entrypoint**: `md_lint.py` | **Stage**: `V3 (已完成)` | **Independent Reviews**: `1`

## Summary
Offline Markdown documentation linter validating GitHub-compatible heading anchors, relative file targets, reference links, missing image alt text, and code-fence closure.

## Real-World Demand Evidence
Real-world engineering demand: Broken internal #heading anchors, stale relative file links, and unclosed code fences silently degrade OSS READMEs and documentation portals.

## Independent Review & V3 Iteration
Reviewer C caught CRITICAL github_slug space-collapsing bug (C++ & Python), missing query/URL-decoding, nested parens, ignored reference links, and Windows paths; all fixed in V3 (3/3 tests PASS).

## References
- [GitHub Flavored Markdown Spec (GFM)](https://github.github.com/gfm/)
- [lychee: Fast Async Link Checker](https://github.com/lycheeverse/lychee)
- [markdownlint: Markdown Style & Syntax Rules](https://github.com/DavidAnson/markdownlint)
