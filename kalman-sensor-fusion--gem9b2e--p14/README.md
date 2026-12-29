# Kalman & EKF Sensor Fusion Studio (`P14` · Batch `20261230-gem-9b2e`)

- **Category**: `F` | **Status**: `已完成 (V3)` | **Independent Reviews**: `1`
- **Entrypoint**: `index.html`

## Overview
Interactive 2D unicycle Extended Kalman Filter sensor fusion studio comparing noisy GPS, dead-reckoning odometry, and EKF fusion with 2-sigma uncertainty visualization and Python numerical verification.

## V2 Independent Review & Fixes
V2 FIX: aligned Python verify_ekf.py process noise Q to physical odometry variance; Reviewer C stress-tested 5/5 fresh seeds (EKF RMSE 0.225-0.258 vs GPS 1.15-1.22 and DR 0.53-3.36).

## References
- [Thrun, Burgard & Fox (2005) Probabilistic Robotics](http://www.probabilistic-robotics.org/)
- [Roger Labbe: Kalman and Bayesian Filters in Python](https://github.com/rlabbe/Kalman-and-Bayesian-Filters-in-Python)
- [Welch & Bishop (2006) An Introduction to the Kalman Filter](https://www.cs.unc.edu/~welch/media/pdf/kalman_intro.pdf)
