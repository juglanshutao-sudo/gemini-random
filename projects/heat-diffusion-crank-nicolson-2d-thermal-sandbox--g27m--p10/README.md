# 2D Thermal Diffusion Sandbox (Peaceman-Rachford ADI vs Explicit FTCS)

- **Batch / Slot**: `20261231-g27m` / `P10`
- **Domain**: `F` | **Exploration R&D**: `False` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `web/index.html`

## 1. Overview & Core Mechanism
Interactive 2D heat diffusion sandbox and Python numerical engine comparing unconditionally stable Peaceman-Rachford ADI Crank-Nicolson against CFL-limited explicit FTCS.

**Core Mechanism**: Thomas-algorithm tridiagonal ADI sweeps with interior Dirichlet boundary coupling, live CFL indicator, thermal brush/sink painting, and zero-dependency Canvas heatmap.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/kimy-de/crank-nicolson-2d
- https://github.com/AbhilashReddyM/GeometricMultigrid
- https://github.com/gauvain-thomas/Geometric-Multigrid

**Gap Analysis**: Academic 2D Crank-Nicolson and multigrid repositories are batch Python scripts without live interactive boundary painting or side-by-side FTCS CFL blow-up comparison; this project pairs a verified Python ADI engine with a direct-to-browser Canvas thermal studio.

## 3. Key Verification Results & Findings
支持在浏览器中实时对比 Peaceman-Rachford ADI（无条件稳定）与显式 FTCS（超 CFL 数值爆炸），并提供 Python 引擎单测校验。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
