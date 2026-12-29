# Bearings-Only Maneuvering Target Tracking Benchmark (EKF vs UKF vs Bootstrap PF)

- **Batch / Slot**: `20261230-g2b7` / `P01`
- **Category**: `F` | **Exploration**: `True` | **Real-Demand**: `False`
- **Stage**: `V3` (Reviewed & Verified)
- **References**: rlabbe/filterpy, dstl/Stone-Soup, nchopin/particles

## V2–V3 Review Fixes
Fixed symmetric 50/50 bimodal prior & midpoint EKF/UKF, nonnegative UKF weights + S floor, exact PF likelihood parity.
