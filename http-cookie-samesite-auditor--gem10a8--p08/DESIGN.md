# DESIGN.md — HTTP Set-Cookie Security & RFC 6265bis Prefix Auditor

## 1. Aesthetic Direction & Differentiation
- **Chosen World**: Light Editorial Security Workbench
- **Skills Applied**: `antigravity-designer` (`46667ef`), `frontend-design` (`719bc4d`), `web-design-engineer` (`bd5d426`), `impeccable` (`a4c4862`).

## 2. Explored Design Directions (>=3)
- 1. **Light Editorial Security Workbench (Selected)**: Alabaster `#f6f8fa`, crisp white 2-column split panes, live top severity tally strip (`CRITICAL`/`HIGH`/`MEDIUM`/`PASS`), semantic left-border finding cards.
- 2. **Dark Hacker Terminal**: Black background with neon cyan buttons (rejected as fatigued dark-template default).
- 3. **Single-Column Accordion**: Stacked input and collapsible findings (rejected—slower to compare headers and findings simultaneously).

## 3. Concrete Craft & Layout Decisions
- Redesigned into a clean 2-column side-by-side security auditor with live severity tally pills in the header.
- Applied semantic WCAG AA+ severity color coding (crimson CRITICAL, burnt-orange HIGH, ochre MEDIUM, forest PASS) on crisp white cards.
- Preserved all 11 RFC 6265bis rules (`CK001–CK011`), XSS-safe HTML escaping, and hardened-example one-click verification.

## 4. Verification Gate
- `design_kit.py audit index.html`: 0 errors.
- Real headless Chromium screenshots captured in `polish_evidence/` (`before_1440.png`, `before_390.png`, `after_1440.png`, `after_390.png`).
- Zero horizontal overflow at `1440x900` and `390x844`; zero console `SEVERE` errors; all interactive functional regression checks PASS.
## Round-3 Blind Critic Remediation
- Enforced strict one-per-line `Set-Cookie` input (`white-space: pre; overflow-x: auto; wrap="off"`) so headers never wrap across two lines.
- Switched mobile summary badges to a balanced `2×2` grid and tightened mobile textarea height so `Compliance Findings` starts cleanly above the fold on 390px viewports.
- Upgraded the Parsed Attribute Matrix to an RFC-spec tabular ledger (`Cookie / Sec / HttpOnly / SameSite / Status`) and added 36px bottom page padding on desktop.
