"""Single-threaded V2 Benchmark for GP Acquisition Functions (Normalized Noise + Sobol + Wilcoxon)."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import qmc, wilcoxon

from gp_bo import ExactGP, acquire_ei, acquire_pi, acquire_thompson, acquire_ucb


def branin_2d(X: np.ndarray) -> np.ndarray:
    x1 = X[:, 0] * 15.0 - 5.0
    x2 = X[:, 1] * 15.0
    a, b, c, r, s, t = 1.0, 5.1 / (4 * np.pi ** 2), 5.0 / np.pi, 6.0, 10.0, 1.0 / (8 * np.pi)
    return a * (x2 - b * x1 ** 2 + c * x1 - r) ** 2 + s * (1 - t) * np.cos(x1) + s


def multimodal_2d(X: np.ndarray) -> np.ndarray:
    dx = (X[:, 0] - 0.37) * 4.0
    dy = (X[:, 1] - 0.71) * 4.0
    return -20.0 * np.exp(-0.2 * np.sqrt(0.5 * (dx ** 2 + dy ** 2))) - np.exp(0.5 * (np.cos(2 * np.pi * dx) + np.cos(2 * np.pi * dy))) + 20.0 + np.e


def run_bo(obj_fn, f_star: float, acq: str, seed: int, n_init: int = 6, n_steps: int = 28, noise_std: float = 0.0):
    rng = np.random.default_rng(seed)
    X = rng.uniform(0.0, 1.0, size=(n_init, 2))
    y_true = obj_fn(X)
    y_obs = y_true + rng.normal(0.0, noise_std, size=n_init)
    sobol = qmc.Sobol(d=2, scramble=True, seed=seed)

    regrets = [float(np.min(y_true) - f_star)]
    step_ms = []
    for step in range(1, n_steps + 1):
        X_cand = sobol.random(256)
        t0 = time.perf_counter()
        if acq == "Random":
            idx = int(rng.integers(0, len(X_cand)))
        elif acq == "Sobol":
            idx = 0
        else:
            gp = ExactGP(lengthscale=0.22, noise_var=max(noise_std ** 2, 1e-6))
            gp.fit(X, y_obs)
            if acq == "Thompson":
                scores = acquire_thompson(gp, X_cand, rng)
            else:
                mu, std = gp.predict(X_cand)
                if noise_std > 0:
                    mu_obs, _ = gp.predict(X)
                    y_best = float(np.min(mu_obs))
                else:
                    y_best = float(np.min(y_obs))
                if acq == "EI":
                    scores = acquire_ei(mu, std, y_best, xi=0.01)
                elif acq == "PI":
                    scores = acquire_pi(mu, std, y_best, xi=0.01)
                elif acq == "GP-UCB":
                    scores = acquire_ucb(mu, std, beta=2.5)
                else:
                    raise ValueError(acq)
            idx = int(np.argmax(scores))
        step_ms.append((time.perf_counter() - t0) * 1000.0)
        x_next = X_cand[idx : idx + 1]
        yt = float(obj_fn(x_next)[0])
        yo = yt + float(rng.normal(0.0, noise_std))
        X = np.vstack([X, x_next])
        y_true = np.append(y_true, yt)
        y_obs = np.append(y_obs, yo)
        regrets.append(float(np.min(y_true) - f_star))
    return regrets, float(np.median(step_ms))


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    tasks = [
        ("branin_clean", branin_2d, 0.39788735772973816, 0.0),
        ("branin_noisy", branin_2d, 0.39788735772973816, 0.5),
        ("multimodal_2d", multimodal_2d, 0.0, 0.05),
    ]
    acqs = ["Random", "EI", "GP-UCB", "PI", "Thompson"]
    seeds = list(range(12))
    n_steps = 28

    summary = {}
    wilcoxon_vs_random = {}
    for tname, fn, f_star, nstd in tasks:
        summary[tname] = {}
        final_by_alg = {}
        for a in acqs:
            all_reg, all_ms = [], []
            for s in seeds:
                reg, ms = run_bo(fn, f_star, a, seed=300 + s, n_steps=n_steps, noise_std=nstd)
                all_reg.append(reg)
                all_ms.append(ms)
            arr = np.array(all_reg)
            final_by_alg[a] = arr[:, -1]
            summary[tname][a] = {
                "regret_median": np.median(arr, axis=0).tolist(),
                "regret_p25": np.percentile(arr, 25, axis=0).tolist(),
                "regret_p75": np.percentile(arr, 75, axis=0).tolist(),
                "final_regret_median": float(np.median(arr[:, -1])),
                "step_ms_median": float(np.median(all_ms)),
            }
        wilcoxon_vs_random[tname] = {}
        for a in acqs[1:]:
            try:
                _, pval = wilcoxon(final_by_alg[a], final_by_alg["Random"], alternative="less")
                wilcoxon_vs_random[tname][a] = round(float(pval), 5)
            except ValueError:
                wilcoxon_vs_random[tname][a] = 1.0

    (out_dir / "bo_acq_metrics.json").write_text(
        json.dumps({"seeds": len(seeds), "n_init": 6, "n_steps": n_steps, "lengthscale": 0.22, "ucb_beta": 2.5, "xi": 0.01, "wilcoxon_p_vs_random": wilcoxon_vs_random, "tasks": summary}, indent=2) + "\n",
        encoding="utf-8",
    )

    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.0), dpi=150)
    colors = {"Random": "#7f7f7f", "EI": "#1f77b4", "GP-UCB": "#2ca02c", "PI": "#ff7f0e", "Thompson": "#9467bd"}
    titles = {
        "branin_clean": "A. Branin-2D (Noise-Free)",
        "branin_noisy": "B. Branin-2D (Noisy σ = 0.5)",
        "multimodal_2d": "C. Multimodal Ackley-2D (σ = 0.05)",
    }
    evals = np.arange(6, 6 + n_steps + 1)

    for ax, (tname, _, _, _) in zip(axes, tasks):
        for a in acqs:
            d = summary[tname][a]
            med = np.maximum(d["regret_median"], 1e-4)
            p25 = np.maximum(d["regret_p25"], 1e-4)
            p75 = np.maximum(d["regret_p75"], 1e-4)
            lbl = f"{a} ({d['step_ms_median']:.2f} ms/step)" if tname == "branin_clean" else a
            ax.semilogy(evals, med, color=colors[a], linewidth=1.9, label=lbl)
            ax.fill_between(evals, p25, p75, color=colors[a], alpha=0.11)
        ax.set_xlim(6, 6 + n_steps)
        if tname in ("branin_clean", "branin_noisy"):
            ax.set_ylim(5e-3, 30.0)
        ax.set_title(titles[tname])
        ax.set_xlabel("Total Function Evaluations")
        ax.set_ylabel("True Simple Regret (log, Median & IQR)")
        ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=True, fontsize=8.3, title="Median step time from Panel A (Sobol-256 pool)", title_fontsize=7.5)
    fig.suptitle("Batch 18 P04 V2 — GP BO Acquisitions (Normalized Noise Var, Incumbent=min μ, 12 seeds)", fontweight="bold")
    fig.tight_layout(rect=[0, 0.11, 1, 0.94])
    fig.savefig(out_dir / "bo_acq_benchmark.png")
    plt.close(fig)
    print("P04 V2 benchmark complete. Wilcoxon p vs Random:", json.dumps(wilcoxon_vs_random))


if __name__ == "__main__":
    main()
