# Stiff ODE Solvers Benchmark (RK4 / Implicit Euler / TR-BDF2 / Rosenbrock-2)

- **Batch / Slot**: `20261231-g27m` / `P01`
- **Domain**: `F` | **Exploration R&D**: `True` | **Real-Demand Utility**: `False`
- **Stage**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/benchmark.py`

## 1. Overview & Core Mechanism
Controlled stiff ODE benchmark comparing explicit RK4, Implicit Euler, L-stable TR-BDF2, and linearly implicit Rosenbrock-2 on Dahlquist, Van der Pol (mu=50), and Robertson chemical kinetics.

**Core Mechanism**: L-stable TR-BDF2 (gamma=2-sqrt(2)) and Rosenbrock-2 with relative+absolute Newton tolerances (atol=1e-15, rtol=1e-12), independent SciPy Radau (rtol=1e-12, atol=1e-14) reference, and Robertson mass-conservation audit.

## 2. Verified Reference Projects & Gap Analysis
- https://github.com/sciml/differentialequations.jl
- https://github.com/scipy/scipy
- https://github.com/topics/radau

**Gap Analysis**: SciPy solve_ivp and DifferentialEquations.jl encapsulate stiff integrators behind adaptive controllers, making fixed-step stability boundaries and mass-conservation drifts harder to inspect directly; this lab isolates fixed-step RK4, Implicit Euler, TR-BDF2, and Rosenbrock-2 side-by-side against an independent Radau reference.

## 3. Key Verification Results & Findings
- **Robertson (`t=40, h=0.05`)**: `RK4` 发散，`Rosenbrock2` 在固定大步长 `h=0.05` 下发散；`ImplicitEuler` 稳定（`err=1.743e-4`, `mass_err=4.44e-16`, `53.284 ms`），`TR-BDF2` 达到 **`err=7.315e-9`**（`mass_err=1.32e-13`, `107.433 ms`）。
- **Van der Pol (`mu=50, t=5`)**: `RK4` 在 `h >= 0.025` 发散；`Rosenbrock2` 以更高精度（`~1e-7` 至 `~9e-11`）和更低耗时领先 `TR-BDF2` 与 `ImplicitEuler`。

## 4. Quick Start & Automated Verification
```bash
python3 -m unittest discover -s tests -v
```
