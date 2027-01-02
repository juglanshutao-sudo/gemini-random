# SDF Raymarching & Smooth-Boolean CSG Studio

- **Batch / Slot**: `20261230-g5e3` / `P12`
- **Category**: `B` (Interactive / AI / Systems)
- **Stage**: `V3` (`tests_passed: true`)
- **Entry Point**: `index.html`
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`

## Overview

Interactive Signed Distance Field (SDF) raymarching studio featuring sphere/box/torus primitives, polynomial smooth-min CSG blending, subtraction, central-difference normals, soft shadows, and ambient occlusion.

## Core Mechanism

Pure JS SDF math kernel with normalized/validated ray direction rd, interior ray-start handling (d < 0), smooth-min/subtract CSG operators, and real-time Canvas pixel shader preview.

## Verified Results & Findings

Interactive sliders for CSG blend radius k, orbit camera, and operation presets; SDF math kernel and CSG operators verified by Node.js unit tests (headless browser rendering blocked by sandbox Chromium zygote).

## V2 Adversarial Review Remediation

- Normalized and validated ray direction rd against zero-length vectors.
- Handled interior ray starts (d < 0) cleanly and added unit tests covering opSubtract and sdBox.

## How to Run & Verify

```bash
node tests/test_sdf_engine.js
```

## Verified References

- https://github.com/libfive/libfive
- https://mercury.sexy/hg_sdf/
- https://github.com/glslify/glsl-smooth-min
- https://blog.maximeheckel.com/posts/painting-with-math-a-gentle-study-of-raymarching/
