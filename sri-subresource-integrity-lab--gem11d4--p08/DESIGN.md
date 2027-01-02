# DESIGN.md — Subresource Integrity (SRI) Hash Generator & HTML Auditor

## 1. Aesthetic Direction & Anti-Template Rationale
- **Theme**: *Swiss Cryptographic Security Spec Sheet* — pure crisp white (`#FFFFFF`) cards on a cool technical slate-alabaster ground (`#F3F5F9`), authoritative W3C cobalt (`#0F3D91`) primary controls, and high-contrast semantic severity badges (`CRITICAL` crimson `#B91C1C`, `HIGH` burnt orange `#C2410C`, `MEDIUM` amber `#B45309`, `PASS` emerald `#15803D`).
- **Macro Layout**: Balanced 2-column engineering workbench (Left: Offline SRI Digest Generator with auto-computed SHA-256/384/512 output rows; Right: External Subresource HTML Auditor with 2×2 severity KPI strip + left-bordered finding cards sorted by severity descending).
- **Typography**: Clean neo-grotesque sans (`system-ui`) for interface hierarchy paired with crisp tabular monospace (`ui-monospace`) for integrity strings, HTML snippets, and rule codes (`SRI001`–`SRI004`).

## 2. Substantive Upgrade Directions
1. **Offline Pure-JS SHA-256 Fallback + Auto-Compute on Load**: Added pure-JS FIPS 180-4 SHA-256 fallback when `crypto.subtle` is restricted on `file://` origins (while preferring Web Crypto API for SHA-256/384/512 on HTTPS/localhost), so real verified SRI hashes render immediately on load.
2. **Severity-Sorted Findings & Summary KPI Strip**: Added a 4-cell summary bar (`CRITICAL`, `HIGH`, `MEDIUM`, `COMPLIANT TAGS`), sorted findings by severity descending, and replaced dark-box clutter with sharp 1px Swiss spec tables and non-wrapping clean code editors.
3. **Zero-Overflow Desktop & Mobile Fit**: Locked two-column balance cleanly inside `1440×900` and adapted smoothly to `390×844` with a balanced 2×2 KPI grid, zero horizontal overflow, and `resize: none` textareas.

## 3. Tokens & Constraints
- Ground: `#F3F5F9` | Surface: `#FFFFFF` | Border: `#D5DCE6`
- Primary Ink: `#0F172A` | Muted Ink: `#475569` | Cobalt Accent: `#0F3D91`
- Breakpoints: Desktop `>= 920px` (2-column workbench); Mobile `< 920px` (single column, 2×2 KPI grid, zero overflow).
