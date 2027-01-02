# Thermal Bridge Truss Simulator (2D Direct Stiffness Method + Euler Buckling)

- **Batch / Slot**: `20261230-g2b7` / `P11`
- **Category**: `A` | **Exploration**: `False` | **Real-Demand**: `False`
- **Stage**: `V3` (Reviewed & Verified)
- **References**: egeland/bridge-designer, anastruct/anaStruct, amandaghassaei/TrussOptimization2D

## V2–V3 Review Fixes
Replaced falsy || with ?? for explicit alpha=0 (Invar) support and switched to matrix-norm-relative pivot tolerance.
