# OPTICS Reachability-Distance Density Clustering Engine

> Batch `20261231-g25e` · Slot `P14` · Domain `E` · Category `ai_ml` · Stage `V3`

## Overview
Pure-Python OPTICS (Ordering Points To Identify the Clustering Structure) engine implementing core-distance, reachability-distance priority-queue ordering, DBSCAN-equivalent flat cuts, and Ankerst et al. (1999) Xi steep-area variable-density cluster extraction.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests
```

## V2 Adversarial Review Highlights

- Closed R5 P0 by replacing the naive stack in extract_xi_valleys with Ankerst et al. (1999) steep-down/steep-up area and mib tracking that never spans infinite-reachability spikes.
- Added point dimensionality validation in _euclid/fit and strengthened Xi tests to assert exact 2-cluster recovery with zero inf-spanning valleys.

## Authoritative References

- [Ankerst, Breunig, Kriegel & Sander (SIGMOD 1999), OPTICS: Ordering Points To Identify the Clustering Structure](https://sigmodrecord.org/?smd_process_download=1&download_id=6955)
- [scikit-learn Documentation — sklearn.cluster.OPTICS](https://scikit-learn.org/stable/modules/generated/sklearn.cluster.OPTICS.html)
- [OPTICS algorithm — Wikipedia](https://en.wikipedia.org/wiki/OPTICS_algorithm)
