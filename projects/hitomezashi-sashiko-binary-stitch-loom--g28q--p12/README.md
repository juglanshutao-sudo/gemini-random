# Hitomezashi Sashiko Binary Stitch Loom

- **Batch / Slot**: `20261231-g28q` / `P12`
- **Category**: `B` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `web/index.html`

## Overview
Generative Hitomezashi Japanese sashiko stitch pattern loom with provable bipartite 2-coloring of dual regions, SVG export, and interactive binary-string canvas editor.

## Core Mechanism
Parity-driven horizontal/vertical stitch generator, O(R*C) exact dual-graph 2-coloring, clean SVG vector exporter, and live binary-pattern canvas weaver.

## Key Empirical / Functional Findings
Every internal vertical and horizontal boundary in the 2-colored dual grid obeys exact XOR stitch-crossing parity, exporting crisp standalone SVG artwork.

## Reference Projects & Gap Analysis
- https://github.com/evoluteur/sashiko-maker
- https://github.com/program-sam/Hitomezashi-Stitch-Patterns-Generator
- https://github.com/topics/pattern-generator

**Gap Analysis**: Compared against basic line-only Hitomezashi generators, this studio implements exact dual-graph 2-coloring with invariant verification across both horizontal and vertical stitch boundaries plus standalone SVG export.

## Verification & Independent Review
- **Reviewers**: 1 independent systems & interactive QA reviewer (R5)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
