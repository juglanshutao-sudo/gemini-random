# Adversarial Review & V2 Remediation Log (P04)

- **Reviewers**: R1 (Fairness & Methodology), R2 (Math & Correctness), R3 (Visual & Statistical).
- **Key Findings**:
  1. V1 `self._cache` broke sublinear memory; `exact.keys()` leaked oracle keys to CM/CS.
  2. V1 `MisraGries.update(item, count > 1)` violated decrement invariant; `CountSketch` `max(0, ...)` introduced upward bias.
  3. V1 Space-Saving linear scan was `O(k)` per event and `0.0` values vanished on log-y plot.
- **V2 Remediations**:
  1. Replaced `_cache` with universal multiply-shift hashing and added bounded Top-20 trackers to CM/CS.
  2. Fixed weighted Misra-Gries loop invariant, removed `max(0, ...)` clamp, upgraded Space-Saving to lazy min-heap, matched ~510-slot budgets, and annotated `0.0 (exact)` points on `assets/benchmark.png`.
