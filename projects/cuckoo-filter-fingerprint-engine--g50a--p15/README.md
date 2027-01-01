# Cuckoo Filter Fingerprint & Transactional Kick-Out Engine

- **Batch**: `20270101-g50a` | **Slot**: `P15` | **Category**: `G` | **Track**: `standard` | **Stage**: `V3`

## Overview

Pure-Python Cuckoo Filter engine supporting partial-key cuckoo hashing, O(1) lookup/deletion, configurable fingerprint bit widths, binary serialization, and transactional kick-out rollback on table full.

## Reference Projects & Gap Analysis

- [efficient/cuckoofilter (Fan et al., CoNEXT 2014)](https://github.com/efficient/cuckoofilter): Original C++ reference; our pure-Python engine adds transactional rollback so failed inserts never corrupt or drop existing items.
- [RedisBloom CF.* Cuckoo Filter](https://redis.io/docs/latest/develop/data-types/probabilistic/cuckoo-filter/): Redis module; requires Redis server whereas our engine is an embeddable zero-dependency Python library.
- [seiflotfy/cuckoofilter (Go)](https://github.com/seiflotfy/cuckoofilter): Go implementation; our V2 engine explicitly guarantees atomic rollback on `max_kicks` exhaustion.

## Key Verification & Empirical Findings (V2 -> V3)

Verified zero false negatives, O(1) deletion, empirical false positive rate matching theoretical bounds, and V2 atomic rollback preserving 100% of existing items when an insertion hits `max_kicks`.

## Independent Adversarial Review & V2 Remediation Summary

- R5 (Studios & Systems QA): Found P0 bug where a failed `insert()` mutated buckets during kick-out without rollback, silently losing an existing item. Fixed in V2 with full bucket snapshot/rollback and verified with a dedicated full-table rollback unit test.

## Quick Start & Reproducibility

```bash
python3 -m unittest discover -s tests -v
```

## Environment & Delivery Notes

- Repository status: `completed_local_pending_remote_push` (sandbox lacks GitHub remote credentials).
