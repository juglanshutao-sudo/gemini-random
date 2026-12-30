# Gielis Superformula Polar Symmetry Loom & SVG Exporter

- **Batch / Slot**: `20261231-g29r` / `P12`
- **Category**: `B` (Interactive / Systems)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `web/index.html`

## Overview

Interactive polar symmetry studio exploring Johan Gielis's Superformula across rotational symmetry m, shape exponents (n1, n2, n3), and scaling axes (a, b) with live canvas rendering and one-click SVG export.

## Core Mechanism

Overflow-guarded polar radius evaluator in Python & JS with negative-exponent singularity handling, full 6-parameter sliders (m, n1, n2, n3, a, b), and browser/Python SVG polyline export.

## Key V2 Adversarial Review Remediations

Fixed OverflowError for tiny n1 + large a/b, guarded near-zero cos/sin under negative n2/n3, added a/b sliders, Number.isFinite guard, and one-click browser SVG export.

## Verified Reference Projects & Gap Analysis

- https://github.com/macshonle/gielis-formulaic-icon
- https://gist.github.com/ednisley/0df674e7ece624250dcb
- https://github.com/w8r/liang-barsky

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
