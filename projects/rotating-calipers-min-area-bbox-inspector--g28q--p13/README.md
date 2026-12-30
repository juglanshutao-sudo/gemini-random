# Rotating Calipers Minimum-Area Bounding Box Inspector

- **Batch / Slot**: `20261231-g28q` / `P13`
- **Category**: `D` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `web/index.html`

## Overview
Interactive computational geometry inspector computing Andrew's monotone-chain convex hull and exact minimum-area oriented bounding box (OBB) via edge-aligned caliper projections.

## Core Mechanism
Pre-sort finite coordinate validation, Andrew's O(n log n) convex hull, edge-aligned caliper OBB solver with degenerate/collinear guards, and click-to-add interactive canvas inspector.

## Key Empirical / Functional Findings
Recovers exact 8.00000 area on arbitrarily rotated 4x2 rectangles and gracefully handles collinear and sub-epsilon degenerate point clouds.

## Reference Projects & Gap Analysis
- https://github.com/DreamVersion/RotatingCalipers
- https://github.com/rowanwins/smallest-enclosing-circle
- https://github.com/hbf/miniball

**Gap Analysis**: Compared against library-only caliper implementations, this project provides both a hardened Python geometry module handling collinear/degenerate clusters and a live interactive canvas inspector.

## Verification & Independent Review
- **Reviewers**: 1 independent systems & interactive QA reviewer (R5)
- **Visual Verification**: `blocked_by_sandbox_chromium_zygote`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
