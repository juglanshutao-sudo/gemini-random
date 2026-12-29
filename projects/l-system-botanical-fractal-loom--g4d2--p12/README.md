# L-System Botanical Fractal Loom & Turtle Renderer

- **Batch / Slot**: `20261230-g4d2` / `P12`
- **Category**: `B` (Interactive / AI / Systems)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `index.html`
- **Independent Review**: 1 independent reviewer (Interactive/AI/Systems Adversarial Review)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview

Interactive Lindenmayer System (L-System) botanical generator and SVG/Canvas turtle renderer with bracketed branching presets, live angle/depth controls, and safe expansion caps.

## Core Mechanism

Symbol-boundary-safe string rewriter, strict bracket-stack turtle interpreter, and botanical preset gallery (fern, bush, Koch, dragon, Sierpinski).

## V2 Adversarial Review Fixes

- Validated `iterations >= 0` and `maxLen >= 0` inputs.
- Stopped expansion cleanly at symbol boundaries without splitting bracketed substrings mid-rule.
- Threw `SyntaxError` on unmatched closing `]` brackets in the turtle stack interpreter.

## How to Run & Verify

```bash
node --test tests/test_lsystem.js
```

## Verified References

- https://algorithmicbotany.org/papers/abop/abop.lowquality.pdf
- https://github.com/nylki/lindenmayer
- https://natureofcode.com/fractals/
