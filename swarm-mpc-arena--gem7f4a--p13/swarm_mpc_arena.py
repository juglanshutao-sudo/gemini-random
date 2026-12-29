#!/usr/bin/env python3
"""
Swarm MPC Arena (P13 - Exploratory R&D #3, V2 Fair-Baseline Benchmark)
Decentralized 2D multi-robot collision avoidance benchmark comparing:
  1. apf          : Artificial Potential Fields (attractive goal + repulsive neighbor/wall + shared right-hand tie-breaker)
  2. rvo_lite     : Reciprocal Velocity Obstacle sampling (fixed closing-rate penalty, true ego vel, full-horizon walls, noise-aware margin)
  3. sampling_mpc : Short-Horizon Rollout Sampling-MPC (constant-velocity neighbor prediction + chance-constrained noise margin + shared tie-breaker)

V2 Improvements from 3-Reviewer Audit:
  - Fixed critical RVO-lite bug (flat +120 penalty when c<=0 caused robots to steer straight into neighbors under noise).
  - Restored baseline fairness: true ego state for all controllers, per-observer independent sensor noise,
    shared right-hand symmetry breaker, and full-horizon wall checks for RVO-lite.
  - Added per-robot completion rate (`mean_reached_frac`) alongside episode collision & deadlock rates.
  - Fixed narrow_doorway wall comment (y in [-0.78, 0.78], 1.56m gap).
"""

from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


ROBOT_RADIUS = 0.28
MAX_SPEED = 1.2
DT = 0.1
MAX_STEPS = 260
GOAL_TOL = 0.22


@dataclass
class Wall:
    x1: float
    y1: float
    x2: float
    y2: float


def point_to_segment_dist(px: float, py: float, w: Wall) -> Tuple[float, float, float]:
    vx, vy = w.x2 - w.x1, w.y2 - w.y1
    wx, wy = px - w.x1, py - w.y1
    c1 = vx * wx + vy * wy
    if c1 <= 0.0:
        dx, dy = px - w.x1, py - w.y1
        return math.hypot(dx, dy), w.x1, w.y1
    c2 = vx * vx + vy * vy
    if c2 <= c1:
        dx, dy = px - w.x2, py - w.y2
        return math.hypot(dx, dy), w.x2, w.y2
    t = c1 / c2
    proj_x, proj_y = w.x1 + t * vx, w.y1 + t * vy
    return math.hypot(px - proj_x, py - proj_y), proj_x, proj_y


def build_scenario(name: str, seed: int) -> Tuple[np.ndarray, np.ndarray, List[Wall]]:
    rng = np.random.default_rng(seed)
    jitter = rng.uniform(-0.04, 0.04, size=(8, 2))
    walls: List[Wall] = []

    if name == "antipodal_circle":
        n = 8
        rad = 3.2
        angles = np.linspace(0, 2 * math.pi, n, endpoint=False)
        starts = np.stack([rad * np.cos(angles), rad * np.sin(angles)], axis=1) + jitter[:n]
        goals = -starts.copy()
        return starts, goals, walls

    if name == "narrow_doorway":
        # 3 on left going right, 3 on right going left through gap y in [-0.78, 0.78] (1.56m wide)
        starts = np.array([
            [-3.0, -0.9], [-3.0, 0.0], [-3.0, 0.9],
            [3.0, -0.9], [3.0, 0.0], [3.0, 0.9],
        ], dtype=np.float64) + jitter[:6]
        goals = np.array([
            [3.0, -0.9], [3.0, 0.0], [3.0, 0.9],
            [-3.0, -0.9], [-3.0, 0.0], [-3.0, 0.9],
        ], dtype=np.float64)
        walls = [
            Wall(0.0, 0.78, 0.0, 3.6),
            Wall(0.0, -3.6, 0.0, -0.78),
        ]
        return starts, goals, walls

    if name == "crossing_corridors":
        starts = np.array([
            [-3.2, -0.9], [-3.2, -0.3], [-3.2, 0.3], [-3.2, 0.9],
            [-0.9, -3.2], [-0.3, -3.2], [0.3, -3.2], [0.9, -3.2],
        ], dtype=np.float64) + jitter[:8]
        goals = np.array([
            [3.2, -0.9], [3.2, -0.3], [3.2, 0.3], [3.2, 0.9],
            [-0.9, 3.2], [-0.3, 3.2], [0.3, 3.2], [0.9, 3.2],
        ], dtype=np.float64)
        return starts, goals, walls

    raise ValueError(f"Unknown scenario: {name}")


def _build_candidate_vels() -> np.ndarray:
    cands = [[0.0, 0.0]]
    for sp in (0.55 * MAX_SPEED, MAX_SPEED):
        for k in range(16):
            ang = 2.0 * math.pi * k / 16.0
            cands.append([sp * math.cos(ang), sp * math.sin(ang)])
    return np.asarray(cands, dtype=np.float64)


CAND_VELS = _build_candidate_vels()


def controller_apf(i: int, ego_pos: np.ndarray, ego_vel: np.ndarray, nb_pos: np.ndarray, nb_vel: np.ndarray, goals: np.ndarray, walls: List[Wall], sigma: float) -> np.ndarray:
    to_goal = goals[i] - ego_pos
    d_goal = float(np.linalg.norm(to_goal))
    if d_goal < GOAL_TOL:
        return np.zeros(2)
    f_att = 1.35 * (to_goal / max(d_goal, 1e-6))

    f_rep = np.zeros(2)
    influence = 1.45 + 1.5 * sigma
    for j in range(len(nb_pos)):
        if j == i:
            continue
        diff = ego_pos - nb_pos[j]
        dist = float(np.linalg.norm(diff))
        clearance = dist - 2.0 * ROBOT_RADIUS
        if clearance < influence:
            mag = min(4.5, 0.95 * (1.0 / max(clearance, 0.06) - 1.0 / influence) / max(clearance, 0.06))
            u = diff / max(dist, 1e-6)
            # Shared mild right-hand swirl to break head-on symmetry
            swirl = np.array([u[1], -u[0]]) * 0.25
            f_rep += mag * (u + swirl)

    for w in walls:
        dist, px, py = point_to_segment_dist(ego_pos[0], ego_pos[1], w)
        clearance = dist - ROBOT_RADIUS
        if clearance < 0.9:
            diff = np.array([ego_pos[0] - px, ego_pos[1] - py])
            mag = min(4.0, 0.7 * (1.0 / max(clearance, 0.05) - 1.0 / 0.9))
            f_rep += mag * (diff / max(dist, 1e-6))

    v = f_att + f_rep
    spd = float(np.linalg.norm(v))
    if spd > MAX_SPEED:
        v = v * (MAX_SPEED / spd)
    return v


def controller_rvo_lite(i: int, ego_pos: np.ndarray, ego_vel: np.ndarray, nb_pos: np.ndarray, nb_vel: np.ndarray, goals: np.ndarray, walls: List[Wall], sigma: float) -> np.ndarray:
    to_goal = goals[i] - ego_pos
    d_goal = float(np.linalg.norm(to_goal))
    if d_goal < GOAL_TOL:
        return np.zeros(2)
    v_pref = (to_goal / max(d_goal, 1e-6)) * min(MAX_SPEED, d_goal / DT)

    best_v = np.zeros(2)
    best_cost = 1e18
    # Noise-aware chance-constraint radius
    safe_r = 2.0 * ROBOT_RADIUS + 0.08 + 1.6 * sigma
    tau_horizon = 2.0

    for vc in CAND_VELS:
        cost = float(np.linalg.norm(vc - v_pref))
        for j in range(len(nb_pos)):
            if j == i:
                continue
            rel_p = nb_pos[j] - ego_pos
            rel_v = (2.0 * vc - ego_vel) - nb_vel[j]
            a = float(np.dot(rel_v, rel_v))
            b = -2.0 * float(np.dot(rel_p, rel_v))
            c = float(np.dot(rel_p, rel_p)) - safe_r * safe_r
            if c <= 0.0:
                # V2 Fix: penalize closing rate instead of flat constant so robot steers away
                closing = float(np.dot(rel_p, rel_v)) / max(float(np.linalg.norm(rel_p)), 1e-6)
                cost += 80.0 + max(0.0, closing) * 90.0
                continue
            if a > 1e-6:
                disc = b * b - 4.0 * a * c
                if disc >= 0.0:
                    t_hit = (-b - math.sqrt(disc)) / (2.0 * a)
                    if 0.0 <= t_hit <= tau_horizon:
                        cost += 22.0 / (t_hit + 0.12)
        # Full-horizon wall check matching Sampling-MPC
        for t_w in (0.2, 0.5, 0.9):
            p_w = ego_pos + vc * t_w
            for w in walls:
                d, _, _ = point_to_segment_dist(p_w[0], p_w[1], w)
                if d < ROBOT_RADIUS + 0.06:
                    cost += 120.0 + 30.0 / max(d, 0.05)

        # Shared mild right-hand tie-breaker
        cross = to_goal[0] * vc[1] - to_goal[1] * vc[0]
        if cross < 0:
            cost -= 0.08
        if cost < best_cost:
            best_cost = cost
            best_v = vc
    return best_v


def controller_sampling_mpc(i: int, ego_pos: np.ndarray, ego_vel: np.ndarray, nb_pos: np.ndarray, nb_vel: np.ndarray, goals: np.ndarray, walls: List[Wall], sigma: float) -> np.ndarray:
    gi = goals[i]
    to_g = gi - ego_pos
    d_goal = float(np.linalg.norm(to_g))
    if d_goal < GOAL_TOL:
        return np.zeros(2)

    horizon_steps = 8
    dt_h = 0.15
    safe_r = 2.0 * ROBOT_RADIUS + 0.10 + 1.6 * sigma
    best_v = np.zeros(2)
    best_cost = 1e18

    for vc in CAND_VELS:
        cost = 0.0
        for h in range(1, horizon_steps + 1):
            t = h * dt_h
            p = ego_pos + vc * t
            cost += 1.4 * float(np.linalg.norm(gi - p)) / horizon_steps
            for j in range(len(nb_pos)):
                if j == i:
                    continue
                pj = nb_pos[j] + nb_vel[j] * t
                dist = float(np.linalg.norm(p - pj))
                if dist < safe_r:
                    cost += 220.0 + (safe_r - dist) * 150.0
                elif dist < safe_r + 0.35:
                    cost += 14.0 * math.exp(-4.2 * (dist - safe_r))
            for w in walls:
                dw, _, _ = point_to_segment_dist(p[0], p[1], w)
                if dw < ROBOT_RADIUS + 0.04:
                    cost += 220.0
                elif dw < ROBOT_RADIUS + 0.25:
                    cost += 12.0 * math.exp(-6.0 * (dw - ROBOT_RADIUS))

        cost += 0.22 * float(np.linalg.norm(vc - ego_vel))
        cross = to_g[0] * vc[1] - to_g[1] * vc[0]
        if cross < 0:
            cost -= 0.08
        if cost < best_cost:
            best_cost = cost
            best_v = vc
    return best_v


CONTROLLERS = {
    "apf": controller_apf,
    "rvo_lite": controller_rvo_lite,
    "sampling_mpc": controller_sampling_mpc,
}


def simulate_episode(scenario: str, controller_name: str, noise_sigma: float, seed: int, record_traj: bool = False) -> Dict[str, object]:
    rng = np.random.default_rng(seed + 1000)
    pos, goals, walls = build_scenario(scenario, seed)
    n = len(pos)
    vel = np.zeros((n, 2), dtype=np.float64)
    ctrl_fn = CONTROLLERS[controller_name]

    collided = False
    min_clearance = 999.0
    traj = [pos.tolist()] if record_traj else None
    t0 = time.perf_counter()
    steps_taken = MAX_STEPS

    for step in range(1, MAX_STEPS + 1):
        next_vel = np.zeros_like(vel)
        for i in range(n):
            # V2 Fix: independent per-observer neighbor sensing noise, exact ego odometry
            nb_pos = pos + (rng.normal(0.0, noise_sigma, size=pos.shape) if noise_sigma > 0 else 0.0)
            nb_vel = vel + (rng.normal(0.0, noise_sigma * 0.5, size=vel.shape) if noise_sigma > 0 else 0.0)
            next_vel[i] = ctrl_fn(i, pos[i], vel[i], nb_pos, nb_vel, goals, walls, noise_sigma)

        vel = next_vel
        pos = pos + vel * DT

        for i in range(n):
            for j in range(i + 1, n):
                d = float(np.linalg.norm(pos[i] - pos[j])) - 2.0 * ROBOT_RADIUS
                if d < min_clearance:
                    min_clearance = d
                if d < 0.0:
                    collided = True
            for w in walls:
                dw, _, _ = point_to_segment_dist(pos[i, 0], pos[i, 1], w)
                clr = dw - ROBOT_RADIUS
                if clr < min_clearance:
                    min_clearance = clr
                if clr < 0.0:
                    collided = True

        if record_traj and traj is not None:
            traj.append(pos.tolist())

        dists = np.linalg.norm(goals - pos, axis=1)
        if np.all(dists < GOAL_TOL):
            steps_taken = step
            break

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    dists_final = np.linalg.norm(goals - pos, axis=1)
    reached_frac = float(np.mean(dists_final < GOAL_TOL))
    deadlocked = bool(np.any(dists_final >= GOAL_TOL))

    out = {
        "collision": collided,
        "deadlock": deadlocked,
        "reached_frac": round(reached_frac, 4),
        "min_clearance": round(float(min_clearance), 4),
        "makespan_steps": int(steps_taken),
        "compute_ms_per_step": round(elapsed_ms / max(1, steps_taken), 3),
    }
    if record_traj:
        out["traj"] = traj
        out["goals"] = goals.tolist()
        out["walls"] = [[w.x1, w.y1, w.x2, w.y2] for w in walls]
    return out


def run_benchmark(out_dir: Path, seeds: List[int] = [1, 2, 3, 4, 5]) -> Dict[str, object]:
    out_dir.mkdir(parents=True, exist_ok=True)
    scenarios = ["antipodal_circle", "narrow_doorway", "crossing_corridors"]
    noises = [0.0, 0.08]
    summary: Dict[str, object] = {"seeds": seeds, "scenarios": {}}
    replays: Dict[str, object] = {}

    for scen in scenarios:
        summary["scenarios"][scen] = {}
        replays[scen] = {}
        for sigma in noises:
            sig_key = f"sigma_{sigma:.2f}"
            summary["scenarios"][scen][sig_key] = {}
            for ctrl in CONTROLLERS:
                runs = []
                for idx, sd in enumerate(seeds):
                    rec = (sigma == 0.0 and idx == 0)
                    ep = simulate_episode(scen, ctrl, sigma, sd, record_traj=rec)
                    if rec:
                        replays[scen][ctrl] = {"traj": ep.pop("traj"), "goals": ep.pop("goals"), "walls": ep.pop("walls"), "metrics": ep}
                    runs.append(ep)
                summary["scenarios"][scen][sig_key][ctrl] = {
                    "collision_rate": round(float(np.mean([r["collision"] for r in runs])), 3),
                    "deadlock_rate": round(float(np.mean([r["deadlock"] for r in runs])), 3),
                    "mean_reached_frac": round(float(np.mean([r["reached_frac"] for r in runs])), 3),
                    "mean_min_clearance": round(float(np.mean([r["min_clearance"] for r in runs])), 4),
                    "mean_makespan": round(float(np.mean([r["makespan_steps"] for r in runs])), 1),
                    "mean_step_ms": round(float(np.mean([r["compute_ms_per_step"] for r in runs])), 3),
                }

    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (out_dir / "replay_data.json").write_text(json.dumps(replays), encoding="utf-8")
    _plot_summary(summary, out_dir / "swarm_benchmark.png")
    return summary


def _plot_summary(summary: Dict[str, object], fig_path: Path) -> None:
    scenarios = ["antipodal_circle", "narrow_doorway", "crossing_corridors"]
    scen_labels = ["Antipodal\nCircle", "Narrow\nDoorway", "Crossing\nCorridors"]
    ctrls = ["apf", "rvo_lite", "sampling_mpc"]
    ctrl_labels = ["APF", "RVO-lite (V2)", "Sampling-MPC (V2)"]
    colors = ["#ef4444", "#38bdf8", "#10b981"]

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), dpi=140)
    fig.patch.set_facecolor("#0f172a")
    for ax in axes:
        ax.set_facecolor("#1e293b")
        ax.tick_params(colors="#cbd5e1")
        for sp in ax.spines.values():
            sp.set_color("#334155")

    x = np.arange(len(scenarios))
    w = 0.24

    for i, (c, lbl, col) in enumerate(zip(ctrls, ctrl_labels, colors)):
        vals = [summary["scenarios"][s]["sigma_0.08"][c]["collision_rate"] for s in scenarios]
        axes[0].bar(x + (i - 1) * w, vals, w, label=lbl, color=col)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(scen_labels)
    axes[0].set_ylim(0, 1.15)
    axes[0].set_title("Collision Rate (Noise σ=0.08)", color="#f8fafc", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Fraction of Episodes", color="#cbd5e1")
    axes[0].grid(axis="y", color="#334155", alpha=0.4)

    for i, (c, lbl, col) in enumerate(zip(ctrls, ctrl_labels, colors)):
        vals = [summary["scenarios"][s]["sigma_0.08"][c]["mean_reached_frac"] for s in scenarios]
        axes[1].bar(x + (i - 1) * w, vals, w, label=lbl, color=col)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(scen_labels)
    axes[1].set_ylim(0, 1.15)
    axes[1].set_title("Per-Robot Completion Rate (Noise σ=0.08)", color="#f8fafc", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("Fraction of Robots Reached Goal", color="#cbd5e1")
    axes[1].grid(axis="y", color="#334155", alpha=0.4)

    for i, (c, lbl, col) in enumerate(zip(ctrls, ctrl_labels, colors)):
        vals = [summary["scenarios"][s]["sigma_0.00"][c]["mean_makespan"] for s in scenarios]
        axes[2].bar(x + (i - 1) * w, vals, w, label=lbl, color=col)
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(scen_labels)
    axes[2].set_ylim(0, MAX_STEPS + 20)
    axes[2].set_title("Mean Makespan Steps (Clean σ=0.00)", color="#f8fafc", fontsize=11, fontweight="bold")
    axes[2].set_ylabel(f"Steps ({MAX_STEPS} = timeout)", color="#cbd5e1")
    axes[2].grid(axis="y", color="#334155", alpha=0.4)
    axes[2].legend(facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=9)

    fig.suptitle("Swarm MPC Arena (P13 V2) — Fair-Baseline 5-Seed Decentralized Benchmark", color="#f8fafc", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(fig_path, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Swarm MPC Arena Benchmark (V2)")
    parser.add_argument("--out", default="results", help="Output directory")
    args = parser.parse_args()
    summary = run_benchmark(Path(args.out))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
