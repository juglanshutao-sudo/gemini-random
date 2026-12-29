# Review & Remediation Log — P01 (svd-vs-rsvd-vs-nystrom-lowrank-lab--g8m3--p01)

- **Batch**: `20261230-g8m3`
- **Review Coverage**: 3 independent reviewers (R&D Fairness, Math/Code, Stats/Counterexamples)
- **Final Stage**: `V3` (Tests: PASS; Visual Verification: `verified_via_view_file`)

## Adversarial Review Remediation (V1 -> V2 -> V3)

- Renamed column-norm heuristic to Nystrom-DiagColNorm and implemented true Nystrom-RidgeLev (lambda=0.5*tr(A)/k).
- Replaced diagonal-only spikes with rotated 2-sparse coherent spikes and enforced single-threaded BLAS warmed median+IQR timing.
- Added input/NaN/rank guards and fixed Panel 3 Pareto annotation offsets (visually re-verified via view_file).

## Post-Remediation Verification

n=300, k=20 (coherent_spiked_psd): Exact-SVD fro=0.0064 (7.98ms); rSVD(q=0) fro=0.0085 (0.69ms); rSVD(q=1) fro=0.0064 (1.03ms, 7.7x faster); rSVD(q=2) fro=0.0064 (1.42ms); Nystrom-Uniform fro=0.9242 (0.43ms); Nystrom-DiagColNorm fro=0.1914 (0.53ms); Nystrom-RidgeLev fro=0.2292 (2.61ms).
