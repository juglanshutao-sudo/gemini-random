# systemd Unit Sandboxing & Exposure Score Auditor CLI

- **Batch / Slot**: `20261230-g4d2` / `P09`
- **Category**: `C` (Real-Demand CLI)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/systemd_auditor.py`
- **Independent Review**: 1 independent reviewer (Real-Demand CLI Adversarial Review)
- **Visual Verification**: `not_applicable_cli`

## Overview

Offline `systemd-analyze security`-inspired unit hardening auditor scoring privilege isolation, filesystem protection, syscall filtering, and capability bounding sets.

## Core Mechanism

INI unit parser supporting backslash line continuations, numeric root (`User=0`) detection, and tiered `ProtectSystem` (`yes`/`full`/`strict`) evaluation.

## V2 Adversarial Review Fixes

- Flagged `User=0` identically to `User=root` or missing `User=`.
- Joined backslash (`\`) line continuations in `parse_unit` before evaluating directives.
- Recognized `ProtectSystem=yes` alongside `full` and `strict` with calibrated exposure scoring.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://github.com/systemd/systemd/issues/45537
- https://github.com/CISOfy/lynis/issues/1574
- https://github.com/priv-kweihmann/systemdlint
