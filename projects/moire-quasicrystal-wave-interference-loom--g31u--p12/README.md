# Moiré & Quasicrystal Wave-Interference Pattern Loom

**Batch**: `20261231-g31u` | **Slot**: `P12` | **Category**: `B` | **Stage**: `V3`

## Overview
Interactive 2D plane-wave interference synthesizer for N-fold quasicrystals and twisted bilayer moiré superlattices with parity-accurate wavevector geometry, frequency/phase controls, and PNG export.

## Core Mechanism
Parity-aware wavevector angles (`2πk/N` for odd N, `πk/N` for even N), symmetric `[-π, π]` sampling grid matching `np.linspace`, and real-time canvas rendering with one-click PNG export.

## Reference Projects & Gap Analysis
- https://github.com/TAdeJong/moire-lattice-generator
- https://github.com/rehanguha/Quasicrystal-Pattern-Python
- https://github.com/makeyourownmaker/QuasicrystalGifs

**Gap Analysis**: Offline Python scripts generate static PNGs/GIFs without real-time twist/phase exploration; this loom unifies Python field synthesis and an interactive browser canvas with matching wavevector parity and PNG export.

## Verified V2 Results & Testing
- **Tests**: 1/1 `unittest` + `node --check web/app.js` passed.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P12` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Systems & Interactive QA reviewer (R5)): Fixed odd/even rotational symmetry parity (`2πk/N` vs `πk/N`); wired `phase` and input validation into `moire_bilayer_field`; aligned Web UI to symmetric `[-π, π]` grid with frequency/phase sliders and PNG canvas export.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `web/index.html`
