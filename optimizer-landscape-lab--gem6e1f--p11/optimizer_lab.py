#!/usr/bin/env python3
"""Optimizer Landscape Lab — SGD+Momentum vs RMSProp vs Adam vs AdamW (Batch 4 P11 - Exploratory R&D)
Refutable Hypothesis:
  On an ill-conditioned 2D Rosenbrock banana valley (condition number ~ 1000) with noisy gradients,
  adaptive preconditioning (Adam/RMSProp) achieves >= 10x lower final loss than SGD+Momentum under
  a shared step budget (500 steps) across 10 seeds; conversely, on a well-conditioned isotropic
  quadratic bowl with small weight decay, SGD+Momentum matches or beats Adam's convergence precision.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def rosenbrock_loss_grad(w: np.ndarray) -> Tuple[float, np.ndarray]:
    x, y = float(w[0]), float(w[1])
    loss = (1.0 - x) ** 2 + 100.0 * (y - x * x) ** 2
    gx = -2.0 * (1.0 - x) - 400.0 * x * (y - x * x)
    gy = 200.0 * (y - x * x)
    return loss, np.array([gx, gy], dtype=np.float64)


def bowl_loss_grad(w: np.ndarray) -> Tuple[float, np.ndarray]:
    # Well-conditioned isotropic quadratic centered at (1, 1)
    d = w - np.array([1.0, 1.0])
    return float(0.5 * np.dot(d, d)), d.copy()


def run_optimizer(opt: str, fn, lr: float, steps: int, seed: int, noise_std: float = 0.05) -> Dict:
    rng = np.random.default_rng(seed)
    w = np.array([-1.2, 1.0], dtype=np.float64)
    v = np.zeros_like(w)
    m = np.zeros_like(w)
    s = np.zeros_like(w)
    beta1, beta2, eps = 0.9, 0.999, 1e-8
    wd = 1e-3 if opt == "AdamW" else 0.0
    curve = []
    for t in range(1, steps + 1):
        loss, g = fn(w)
        if not np.isfinite(loss) or loss > 1e12:
            curve.extend([1e12] * (steps - t + 1))
            break
        curve.append(float(loss))
        g_noisy = g + rng.normal(0.0, noise_std, size=2)
        if opt == "SGD+Momentum":
            v = 0.9 * v + g_noisy
            w = w - lr * v
        elif opt == "RMSProp":
            s = 0.99 * s + 0.01 * (g_noisy * g_noisy)
            w = w - lr * g_noisy / (np.sqrt(s) + eps)
        elif opt in ("Adam", "AdamW"):
            m = beta1 * m + (1.0 - beta1) * g_noisy
            s = beta2 * s + (1.0 - beta2) * (g_noisy * g_noisy)
            m_hat = m / (1.0 - beta1 ** t)
            s_hat = s / (1.0 - beta2 ** t)
            if wd > 0:
                w = w * (1.0 - lr * wd)
            w = w - lr * m_hat / (np.sqrt(s_hat) + eps)
    final_loss, _ = fn(w)
    return {"final_loss": float(min(1e12, final_loss)), "curve": curve}


def run_benchmark(out_dir: Path) -> Dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    seeds = list(range(1, 11))
    steps = 500
    configs = {
        "rosenbrock": (rosenbrock_loss_grad, {"SGD+Momentum": 0.001, "RMSProp": 0.02, "Adam": 0.05, "AdamW": 0.05}),
        "isotropic_bowl": (bowl_loss_grad, {"SGD+Momentum": 0.05, "RMSProp": 0.05, "Adam": 0.05, "AdamW": 0.05}),
    }
    summary: Dict = {"seeds": len(seeds), "steps": steps, "landscapes": {}}
    curves_plot: Dict = {}

    for lname, (fn, lrs) in configs.items():
        summary["landscapes"][lname] = {}
        curves_plot[lname] = {}
        for opt, lr in lrs.items():
            runs = [run_optimizer(opt, fn, lr, steps, s) for s in seeds]
            finals = np.array([r["final_loss"] for r in runs])
            mean_curve = np.mean(np.array([r["curve"] for r in runs]), axis=0)
            summary["landscapes"][lname][opt] = {
                "lr": lr,
                "mean_final_loss": round(float(finals.mean()), 6),
                "std_final_loss": round(float(finals.std(ddof=1)), 6),
                "median_final_loss": round(float(np.median(finals)), 6),
            }
            curves_plot[lname][opt] = mean_curve

    rb = summary["landscapes"]["rosenbrock"]
    bw = summary["landscapes"]["isotropic_bowl"]
    ratio = rb["SGD+Momentum"]["mean_final_loss"] / max(1e-12, rb["Adam"]["mean_final_loss"])
    summary["hypothesis_check"] = {
        "rosenbrock_sgd_loss": rb["SGD+Momentum"]["mean_final_loss"],
        "rosenbrock_adam_loss": rb["Adam"]["mean_final_loss"],
        "adam_vs_sgd_improvement_factor": round(ratio, 2),
        "adam_beats_sgd_10x_on_rosenbrock": bool(ratio >= 10.0),
        "bowl_sgd_loss": bw["SGD+Momentum"]["mean_final_loss"],
        "bowl_adam_loss": bw["Adam"]["mean_final_loss"],
        "sgd_competitive_on_bowl": bool(bw["SGD+Momentum"]["mean_final_loss"] <= bw["Adam"]["mean_final_loss"] * 1.5),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=150)
    colors = {"SGD+Momentum": "#dc2626", "RMSProp": "#d97706", "Adam": "#2563eb", "AdamW": "#059669"}
    for ax, (lname, title) in zip(axes, [("rosenbrock", "Ill-Conditioned Rosenbrock Valley (Noisy)"), ("isotropic_bowl", "Well-Conditioned Isotropic Bowl (Noisy)")]):
        for opt, curve in curves_plot[lname].items():
            ax.semilogy(np.arange(1, steps + 1), np.maximum(1e-7, curve), label=opt, color=colors[opt], linewidth=2.0)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Optimization Step")
        ax.set_ylabel("Mean Loss (Log Scale, 10 Seeds)")
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=9)
    fig.suptitle("Gradient Optimizers Across Curvature Regimes: SGD+Momentum vs RMSProp vs Adam vs AdamW", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "optimizer_benchmark.png")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    res = run_benchmark(Path(__file__).parent / "results")
    print(json.dumps(res["hypothesis_check"], indent=2))
