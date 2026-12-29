#!/usr/bin/env python3
"""Numerical verification for Kalman & EKF Sensor Fusion Studio (Batch 2 P14):
Verifies that 2D EKF fusion of noisy odometry + noisy GPS achieves strictly lower RMSE
than both raw GPS and pure dead-reckoning odometry over a 300-step curved trajectory.
"""
import json
import math
import unittest
import numpy as np


def run_ekf_sim(
    seed: int = 42,
    steps: int = 300,
    gps_sigma: float = 0.85,
    odom_v_sigma: float = 0.16,
    odom_w_sigma: float = 0.12,
):
    rng = np.random.default_rng(seed)
    dt = 0.1
    true_x = np.array([0.0, 0.0, 0.0])  # [x, y, theta]
    dr_x = true_x.copy()
    ekf_x = true_x.copy()
    P = np.diag([0.1, 0.1, 0.05])
    # Process noise matched to physical odometry variance per step
    Q = np.diag([(odom_v_sigma * dt) ** 2 + 1e-3, (odom_v_sigma * dt) ** 2 + 1e-3, (odom_w_sigma * dt) ** 2 + 2e-4])
    R = np.diag([gps_sigma**2, gps_sigma**2])

    err_gps, err_dr, err_ekf = [], [], []
    for k in range(steps):
        v_cmd = 1.2
        w_cmd = 0.35 * math.sin(k * 0.06) + 0.15
        true_x[0] += v_cmd * math.cos(true_x[2]) * dt
        true_x[1] += v_cmd * math.sin(true_x[2]) * dt
        true_x[2] += w_cmd * dt

        v_obs = v_cmd + rng.normal(0, odom_v_sigma)
        w_obs = w_cmd + rng.normal(0, odom_w_sigma)
        dr_x[0] += v_obs * math.cos(dr_x[2]) * dt
        dr_x[1] += v_obs * math.sin(dr_x[2]) * dt
        dr_x[2] += w_obs * dt

        th = ekf_x[2]
        ekf_x[0] += v_obs * math.cos(th) * dt
        ekf_x[1] += v_obs * math.sin(th) * dt
        ekf_x[2] += w_obs * dt
        F = np.array([[1.0, 0.0, -v_obs * math.sin(th) * dt], [0.0, 1.0, v_obs * math.cos(th) * dt], [0.0, 0.0, 1.0]])
        P = F @ P @ F.T + Q

        z = true_x[:2] + rng.normal(0, gps_sigma, size=2)
        H = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
        y = z - H @ ekf_x
        S = H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)
        ekf_x = ekf_x + K @ y
        P = (np.eye(3) - K @ H) @ P

        err_gps.append(float(np.linalg.norm(z - true_x[:2])))
        err_dr.append(float(np.linalg.norm(dr_x[:2] - true_x[:2])))
        err_ekf.append(float(np.linalg.norm(ekf_x[:2] - true_x[:2])))

    return {
        "rmse_gps": round(float(np.sqrt(np.mean(np.square(err_gps)))), 4),
        "rmse_dead_reckoning": round(float(np.sqrt(np.mean(np.square(err_dr)))), 4),
        "rmse_ekf": round(float(np.sqrt(np.mean(np.square(err_ekf)))), 4),
    }


class TestEKF(unittest.TestCase):
    def test_ekf_beats_gps_and_odometry(self):
        res = run_ekf_sim(seed=42)
        self.assertLess(res["rmse_ekf"], res["rmse_gps"] * 0.5)
        self.assertLess(res["rmse_ekf"], res["rmse_dead_reckoning"])


if __name__ == "__main__":
    print(json.dumps(run_ekf_sim(), indent=2))
    unittest.main(verbosity=2)
