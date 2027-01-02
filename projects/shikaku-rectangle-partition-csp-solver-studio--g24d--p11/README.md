# Shikaku Rectangle Partition CSP Solver & Interactive Puzzle Studio

- **Batch / Slot**: `20261231-g24d` / `P11`
- **Domain**: `A` | **Exploration**: `False` | **Real Demand**: `False`
- **Stage**: `V3` (verified after independent adversarial review & V2 remediation)

## Overview
Complete V3 implementation delivered inside the Gemini Random autonomous R&D lab (`gemini-random`).

## References
- https://www.nikoli.co.jp/en/puzzles/shikaku/
- https://en.wikipedia.org/wiki/Shikaku
- https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/rect.html
- https://www.researchgate.net/publication/268995940_Shikaku_and_ripple_effect_are_NP-complete

## V2 Remediation Summary
V2 fixed stuck drag by binding mouseup on window and added live rectangle validation (single clue, exact area, zero overlap, full coverage) & win detection in web/app.js.

## Verification
- Automated unit tests (`python3 -m unittest discover -s tests`): **PASS**
- Independent review (1 reviewer(s)): Systems & Interactive Reviewer
- Environment constraints: `completed_local_pending_remote_push`; `blocked_by_sandbox_chromium_zygote` (for web canvas screenshots).
