# Heyawake Corridor & Connectivity CSP Solver Studio

- **Batch / Slot**: `20261231-g27m` / `P11`
- **Domain**: `A` | **Exploration R&D**: `False` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `web/index.html`

## 1. Overview & Core Mechanism
Interactive Nikoli Heyawake puzzle studio and Python CSP solver enforcing orthogonal non-adjacency, room counts, white-cell connectivity, and 3-room corridor prevention.

**Core Mechanism**: Backtracking CSP with forward checking, incremental white-connectivity flood checks, corridor-crossing pruning, and interactive browser board with live rule diagnostics.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/kyuridenamida/Heyawake
- https://github.com/FloThinksPi/Heyawake-Solver
- https://github.com/FloThinksPi/Heyawake-Solver/actions

**Gap Analysis**: Existing Heyawake solvers hardcode puzzle matrices in Java/C++ without an interactive web studio or live rule-violation highlighter; this project delivers both a validated Python CSP engine and a browser-playable puzzle studio.

## 3. Key Verification Results & Findings
完整支持 Heyawake 四大核心规则（黑格不相邻、房间计数、白格全局连通、白格直线不跨越三房间）与浏览器交互求解。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
