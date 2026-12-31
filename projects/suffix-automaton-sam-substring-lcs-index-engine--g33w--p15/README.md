# Suffix Automaton (SAM) Substring, Occurrence & LCS Index Engine

- **Batch / Slot**: `20261231-g33w` / `P15`
- **Category**: `G` (Interactive / AI / Systems)
- **Status**: `V3` (`completed_local_pending_remote_push`)

## Overview

Linear-time online Suffix Automaton (SAM) engine supporting substring membership, exact occurrence counting across incremental extensions, distinct substring counting, and LCS.

## Verified Results & Verification Notes

Python `unittest` verified substring search, distinct substring count (`9` for `'ababa'`), LCS (`'abab'`), and interleaved `count -> extend -> count` exactness (`'aba' + 'a' -> occ('a') == 3`).

## Reference Projects & Gap Analysis

- [ModelTC/general-sam](https://github.com/ModelTC/general-sam) — Rust implementation with Python bindings; our engine provides a pure-Python zero-dependency SAM with safe interleaved `extend` + `count_occurrences`.
- [GitHub Topic: suffix-automaton](https://github.com/topics/suffix-automaton) — Ecosystem survey of C++/Rust/Python SAM repos; many textbook Python ports suffer from in-place occurrence double-counting on incremental extension.
- [GitHub Topic: suffixautomaton](https://github.com/topics/suffixautomaton) — Reference implementations typically assume static offline build rather than online interleaved query/extend semantics.

## V2 Adversarial Review Remediations

Reviewed by: R5 (Systems & Interactive QA).

- Fixed critical R5 double-accumulation bug by storing immutable `base_occ` (`1` for non-clones, `0` for clones) and accumulating into a fresh `self._occ` array in `_prepare_occurrences()`.
- Enforced `len(ch) == 1` in `extend()` and unified empty-pattern semantics (`count_occurrences('') == text_len + 1`).

## Quick Start & Tests

```bash
python3 -m unittest discover -s tests -v
```
