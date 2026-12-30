# Adversarial Review & Remediation Log — P12 (20261231-g26f)

- **Project**: `celtic-knotwork-plait-interlace-weave-loom--g26f--p12`
- **Independent Reviewers**: R5 (Systems & Interactive QA)
- **Status**: All P0/P1 findings remediated in V2 and re-verified in V3.

## Remediations Applied (V1 -> V2 -> V3)
- Upgraded export_svg() to two-pass under/over interlaced <line> casing matching the Canvas weave instead of flat unbroken polygons.
- Decoupled Ribbon Width slider from wall clearing in web/app.js so adjusting ribbon thickness preserves user-placed break-walls, and added v_walls unit test.

## Verification Evidence
- Unit tests (`python3 -m unittest discover -s tests -v`): **PASSED**
- Frontend JS syntax (`node --check web/app.js`): **PASSED** (headless Chromium blocked by sandbox zygote; recorded honestly)
