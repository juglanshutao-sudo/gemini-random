# Adversarial Review & V2 Remediation Log — P03 (`spectral-psd-periodogram-vs-welch-vs-bartlett-vs-multitaper-bench--g30t--p03`)

- **Batch**: `20261231-g30t`
- **Reviewers**: 3 independent reviewers (R1 Fairness & Methodology, R2 Math & Correctness, R3 Visual & Statistical)
- **Final Verification**: All automated `unittest` checks passing (`V3`).

## Reviewer Findings & V2 Remediations

### R1 (Methodology & Fairness)
- Flagged EDOF/bin-alignment scalloping and Bartlett `k<=12` cap in Panel D.
- **V2 Fix**: Aligned zero-padded `nfft=2048` frequency grids across all 4 estimators and extended Bartlett/Welch/Multitaper sweeps symmetrically up to `15` segments/tapers.

### R2 (Math & Numerical Correctness)
- Flagged odd-`nfft` Nyquist halving bug, short-input zero output in `psd_welch`, and symmetric vs periodic Hann window.
- **V2 Fix**: Corrected one-sided scaling for odd vs even `nfft`, switched to periodic Hann (`sym=False`), and added safe segment-length clamping for short signals.

### R3 (Visual & Statistical Clarity)
- Flagged truncated Bartlett x-lines in Panels B/C and missing 120/132 Hz vertical reference markers.
- **V2 Fix**: Plotted full `120–230 Hz` and `105–150 Hz` curves for all 4 methods and added dotted `120 Hz`, `132 Hz`, and `195 Hz` markers (visually confirmed).
