# pyproject.toml / Lockfile / .python-version Drift Auditor CLI

- **Batch / Slot**: `20261230-g4d2` / `P06`
- **Category**: `C` (Real-Demand CLI)
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/pyproject_auditor.py`
- **Independent Review**: 1 independent reviewer (Real-Demand CLI Adversarial Review)
- **Visual Verification**: `not_applicable_cli`

## Overview

Python dependency governance CLI detecting version drift between `pyproject.toml`, `requirements.txt`, lockfiles, and `.python-version`, including PEP 440 compatible-release (`~=`) semantics.

## Core Mechanism

PEP 440 comparator supporting `~=`, `>=`, `<=`, `==`, `!=`, extras (`[...]`) and environment marker (`;`) stripping, plus blank `.python-version` handling.

## V2 Adversarial Review Fixes

- Implemented PEP 440 compatible-release (`~=`) version range evaluation.
- Stripped extras (`pkg[extra]`) and PEP 508 environment markers (`; python_version < ...`) when parsing `requirements.txt`.
- Guarded blank or whitespace-only `.python-version` files without crashing.

## How to Run & Verify

```bash
python3 -m unittest discover -s tests -v
```

## Verified References

- https://github.com/astral-sh/uv/issues/14841
- https://github.com/pypa/pip-audit/issues/766
- https://github.com/python-poetry/poetry/issues/10356
