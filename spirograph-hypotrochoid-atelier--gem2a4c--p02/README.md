# Spirograph Hypotrochoid & Epitrochoid Gear-Ratio LCM Atelier

- **Project ID**: `spirograph-hypotrochoid-atelier--gem2a4c--p02`
- **Batch**: `20261230-gem-2a4c` (`P02`, Category `A`)
- **Entrypoint**: `index.html`
- **Status**: `已完成 (V3)` | **Independent Reviews**: `1`

## Summary
Interactive parametric gear-curve atelier rendering hypotrochoids and epitrochoids with live gcd(R, r), exact closure revolutions r/gcd(R, r), petal count R/gcd(R, r), and multi-palette Canvas rendering.

## V0–V3 Iteration Log
- **V0**: Zero-overlap verification against 112 historical projects, lab/coordination claim registration, and isolated batch branch creation.
- **V1**: Full core implementation, unit self-tests / numerical verifiers, and multi-seed reproducible benchmarks.
- **V2**: Independent Reviewer A flagged duplicate input+change listeners triggering redundant 18,000-point double redraws on slider commit.
- **V3**: Split input listeners for range sliders from change listeners for select controls to eliminate double-rendering; passed node --check.

## Authoritative References
- [Wolfram MathWorld — Hypotrochoid](https://mathworld.wolfram.com/Hypotrochoid.html)
- [Wolfram MathWorld — Epitrochoid](https://mathworld.wolfram.com/Epitrochoid.html)
- [Lawrence (1972) A Catalog of Special Plane Curves](https://archive.org/details/catalogofspecial0000lawr)
