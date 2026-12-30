# HDBSCAN Mutual-Reachability & Excess-of-Mass Clustering Engine

- **Batch / Slot**: `20261231-g27m` / `P14`
- **Domain**: `E` | **Exploration R&D**: `False` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/hdbscan.py`

## 1. Overview & Core Mechanism
Pure-Python zero-dependency HDBSCAN clustering engine implementing k-th core distances, mutual-reachability Prim MST, condensed tree pruning, and Excess-of-Mass stability selection.

**Core Mechanism**: Overflow-safe math.hypot Euclidean distances, mutual-reachability graph MST, condensed hierarchy extraction, and bottom-up EOM cluster stability optimization.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/scikit-learn-contrib/hdbscan
- https://github.com/scikit-learn/scikit-learn/blob/main/sklearn/manifold/_isomap.py
- https://github.com/lmcinnes/umap

**Gap Analysis**: Production HDBSCAN bindings rely on compiled Cython/C++ extensions that obscure mutual-reachability MST and EOM tree-condensation mechanics; this transparent pure-Python engine exposes every intermediate stage with strict input validation.

## 3. Key Verification Results & Findings
零外部依赖实现变密度聚类（核心距离 → 互达距离 MST → 凝聚树 → EOM 稳定性择优），可区分不同密度簇并识别噪声点。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
