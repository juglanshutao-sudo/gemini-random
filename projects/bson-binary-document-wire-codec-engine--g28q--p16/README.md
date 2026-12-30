# BSON Binary Document Wire Codec Engine

- **Batch / Slot**: `20261231-g28q` / `P16`
- **Category**: `G` | **Stage**: `V3` | **Status**: `completed_local_pending_remote_push`
- **Entry Point**: `src/bson_codec.py`

## Overview
Zero-dependency strict BSON binary wire-format encoder/decoder supporting ObjectId, Binary subtypes, int32/int64, double, UTF-8 strings, UTC datetime, nested documents, and arrays.

## Core Mechanism
Per-element bounds checking (`cur + need <= end - 1`), strict sequential array key validation, Binary subtype preservation, explicit UTC naive-datetime handling, and out-of-range int64 timestamp protection.

## Key Empirical / Functional Findings
Round-trips all core BSON types (including UUID Binary subtype 4 and ObjectId) losslessly while rejecting truncated frames, non-sequential array keys, and out-of-range timestamps with clean ValueError.

## Reference Projects & Gap Analysis
- https://github.com/mongodb/mongo-python-driver
- https://github.com/msgpack/msgpack-python
- https://github.com/vsergeev/u-msgpack-python

**Gap Analysis**: Compared against C-extension PyMongo BSON, this readable pure-Python wire codec enforces strict fuzz-hardened bounds checking and canonical BSON validation for protocol testing and education.

## Verification & Independent Review
- **Reviewers**: 1 independent systems & interactive QA reviewer (R5)
- **Visual Verification**: `not_applicable_cli`
- **Automated Tests**: `python3 -m unittest discover -s tests` -> **PASS**
