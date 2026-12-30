# Manifold Dimensionality Reduction Benchmark (PCA / Kernel PCA / Classical MDS / Isomap)

- **Batch / Slot**: `20261231-g27m` / `P02`
- **Domain**: `E` | **Exploration R&D**: `True` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/benchmark.py`

## 1. Overview & Core Mechanism
Controlled manifold learning benchmark comparing PCA, RBF Kernel PCA, Classical MDS, and geodesic Isomap across S-Curve, Swiss Roll, and Concentric Spheres.

**Core Mechanism**: Compiled scipy.sparse.csgraph.shortest_path geodesic graph with deduplicated k-NN edges, k=10 trustworthiness scoring, and 5-seed mean ± std aggregation.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/scikit-learn/scikit-learn/blob/main/sklearn/manifold/_isomap.py
- https://github.com/scikit-learn/scikit-learn/blob/main/sklearn/manifold/_t_sne.py
- https://github.com/lmcinnes/umap

**Gap Analysis**: Scikit-learn and UMAP expose black-box estimators without unified multi-seed trustworthiness vs. runtime harnesses across both unfoldable (S-Curve) and non-homeomorphic (Concentric Spheres) manifolds; this benchmark pairs transparent NumPy/SciPy implementations with controlled 5-seed diagnostics.

## 3. Key Verification Results & Findings
- **S-Curve (5 seeds, k=10 Trustworthiness)**: `Isomap(k=8)` 达 **`0.9971 ± 0.0004`**，显著优于 `PCA/ClassicalMDS` (`0.9499 ± 0.0077`) 与 `KernelPCA` (`0.9489 ± 0.0056`)。
- **Swiss Roll**: `Isomap` `0.8695 ± 0.0182` vs `PCA/MDS` `0.8671 ± 0.0069`。
- **Concentric Spheres (非同胚流形)**: `PCA/MDS` (`0.8842 ± 0.0031`) > `KernelPCA` (`0.8711 ± 0.0077`) > `Isomap` (`0.8405 ± 0.0546`)。
- **性能修复**: 替换纯 Python Dijkstra 为编译态 `scipy.sparse.csgraph.shortest_path` 后，Isomap 耗时从 `210 ms` 降至 **`30–31 ms`**（约 `7×` 加速）。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
