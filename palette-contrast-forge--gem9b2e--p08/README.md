# Palette Contrast Forge (`P08` · Batch `20261230-gem-9b2e`)

- **Category**: `C` | **Status**: `已完成 (V3)` | **Independent Reviews**: `1`
- **Entrypoint**: `index.html`
- **Real-Demand Evidence**: Designers and frontend engineers need perceptually uniform color ramps that pass WCAG 2.1 contrast and remain distinguishable under color vision deficiency.

## Overview
Interactive OKLCH design-token palette generator using Ottosson OKLab->sRGB conversion, WCAG 2.1 AA/AAA contrast badges, Protan/Deutan/Tritan CVD simulator, and CSS variable export.

## V2 Independent Review & Fixes
Independent Reviewer B verified OKLab math & WCAG contrast logic (PASS WITH MINOR); node --check passed.

## References
- [Björn Ottosson: A Perceptual Color Space for Image Processing (OKLab)](https://bottosson.github.io/posts/oklab/)
- [Evil Martians OKLCH Color Picker](https://oklch.com/)
- [W3C WCAG 2.1 Contrast Ratio Specification](https://www.w3.org/TR/WCAG21/#contrast-minimum)
