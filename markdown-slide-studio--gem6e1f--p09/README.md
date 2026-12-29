# Markdown Slide Studio & Themed HTML Deck Exporter (`P09`)

- **Batch**: `20261230-gem-6e1f`
- **Category**: `D`
- **Entrypoint**: `index.html`
- **Status**: `已完成` (V0–V3)
- **Independent Reviews**: 1

## Overview
Split-pane live Markdown-to-Slide presentation studio supporting headings, lists, fenced code, speaker notes, keyboard navigation, themes, and self-contained themed HTML deck export.

## V2 → V3 Independent Review & Hardening
Reviewer B caught CRLF/whitespace --- slide delimiter failure, unstyled exported HTML, and missing URL.revokeObjectURL; all fixed in V3 and verified with node --check.

## References
- [Marp — Markdown Presentation Ecosystem](https://marp.app/)
- [Slidev — Presentation Slides for Developers](https://sli.dev/)
- [Reveal.js — HTML Presentation Framework](https://revealjs.com/)
