#!/usr/bin/env python3
"""
P11 Exploratory R&D (V3): Post-Hoc Probability Calibration under i.i.d. Overconfidence vs Covariate Shift.
- Fixed V2 reviewer finding: base logits are exact Bayes-optimal (mu * raw) before applying overconfidence gamma=2.6 (T* = 2.6).
- Fixed V2 reviewer finding: Laplace-smoothed Histogram Binning baseline, exact per-seed accuracy preservation check, and accurate shift spec (noise_sd=1.6 => +60% SD / +156% variance).
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def softmax(z: np.ndarray) -> np.ndarray:
    z_shift = z - np.max(z, axis=1, keepdims=True)
    e = np.exp(z_shift)
    return e / np.sum(e, axis=1, keepdims=True)


def nll_loss(probs: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(probs[np.arange(len(y)), y], 1e-12, 1.0)
    return float(-np.mean(np.log(p)))


def compute_ece(probs: np.ndarray, y: np.ndarray, n_bins: int = 15) -> float:
    conf = np.max(probs, axis=1)
    pred = np.argmax(probs, axis=1)
    acc = (pred == y).astype(float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (conf >= lo) & (conf <= hi) if i == 0 else (conf > lo) & (conf <= hi)
        cnt = int(np.sum(mask))
        if cnt > 0:
            ece += (cnt / n) * abs(float(np.mean(acc[mask])) - float(np.mean(conf[mask])))
    return float(ece)


def fit_temperature(z_val: np.ndarray, y_val: np.ndarray) -> float:
    grid = np.linspace(0.4, 5.0, 93)
    best_t = float(min(grid, key=lambda t: nll_loss(softmax(z_val / t), y_val)))
    fine = np.linspace(max(0.2, best_t - 0.12), best_t + 0.12, 49)
    return float(min(fine, key=lambda t: nll_loss(softmax(z_val / t), y_val)))


def fit_vector_scaling(z_val: np.ndarray, y_val: np.ndarray, steps: int = 120, lr: float = 0.15) -> tuple[np.ndarray, np.ndarray]:
    k = z_val.shape[1]
    w = np.ones(k, dtype=float)
    b = np.zeros(k, dtype=float)
    y_oh = np.eye(k)[y_val]
    n = float(len(y_val))
    for _ in range(steps):
        probs = softmax(z_val * w + b)
        diff = (probs - y_oh) / n
        grad_w = np.sum(diff * z_val, axis=0) + 1e-3 * (w - 1.0)
        grad_b = np.sum(diff, axis=0) + 1e-3 * b
        w -= lr * grad_w
        b -= lr * grad_b
    return w, b


def fit_histogram_binning(z_val: np.ndarray, y_val: np.ndarray, n_bins: int = 15):
    """Laplace-smoothed one-vs-rest histogram binning."""
    p_val = softmax(z_val)
    k = p_val.shape[1]
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    tables = np.zeros((k, n_bins), dtype=float)
    for c in range(k):
        yc = (y_val == c).astype(float)
        pc = p_val[:, c]
        for b in range(n_bins):
            lo, hi = edges[b], edges[b + 1]
            mask = (pc >= lo) & (pc <= hi) if b == 0 else (pc > lo) & (pc <= hi)
            cnt = int(np.sum(mask))
            # Laplace smoothing toward bin midpoint
            mid = 0.5 * (lo + hi)
            tables[c, b] = (float(np.sum(yc[mask])) + 1.0 * mid) / (cnt + 1.0)
    return edges, tables


def apply_histogram_binning(z_test: np.ndarray, edges: np.ndarray, tables: np.ndarray) -> np.ndarray:
    p_raw = softmax(z_test)
    n, k = p_raw.shape
    out = np.zeros_like(p_raw)
    n_bins = len(edges) - 1
    for c in range(k):
        idx = np.clip(np.digitize(p_raw[:, c], edges) - 1, 0, n_bins - 1)
        out[:, c] = tables[c, idx]
    row_sum = np.maximum(np.sum(out, axis=1, keepdims=True), 1e-9)
    return out / row_sum


def generate_logits(rng: np.random.Generator, n: int, k: int = 10, mu: float = 2.35, gamma: float = 2.6, noise_sd: float = 1.0):
    y = rng.integers(0, k, size=n)
    raw = rng.normal(0.0, noise_sd, size=(n, k))
    raw[np.arange(n), y] += mu
    # Exact Bayes-optimal logits for N(mu * e_y, I) are mu * raw; multiplying by gamma=2.6 creates true 2.6x overconfidence
    return (mu * raw) * gamma, y


def run_experiment(seeds: int = 12, out_dir: Path | None = None) -> dict:
    methods = ["Uncalibrated", "Temp_Scaling", "Vector_Scaling", "Hist_Binning"]
    metrics = {reg: {m: {"ece": [], "nll": [], "acc": []} for m in methods} for reg in ["iid", "shifted"]}
    t_opts = []
    acc_preserved_all = True

    for s in range(seeds):
        rng = np.random.default_rng(1100 + s)
        z_val, y_val = generate_logits(rng, 1000, gamma=2.6, noise_sd=1.0)
        z_iid, y_iid = generate_logits(rng, 2000, gamma=2.6, noise_sd=1.0)
        z_ood, y_ood = generate_logits(rng, 2000, gamma=2.6, noise_sd=1.6)

        t_opt = fit_temperature(z_val, y_val)
        t_opts.append(t_opt)
        w_vec, b_vec = fit_vector_scaling(z_val, y_val)
        edges, tables = fit_histogram_binning(z_val, y_val)

        for reg, z_te, y_te in [("iid", z_iid, y_iid), ("shifted", z_ood, y_ood)]:
            preds = {
                "Uncalibrated": softmax(z_te),
                "Temp_Scaling": softmax(z_te / t_opt),
                "Vector_Scaling": softmax(z_te * w_vec + b_vec),
                "Hist_Binning": apply_histogram_binning(z_te, edges, tables),
            }
            if reg == "iid":
                acc_u = float(np.mean(np.argmax(preds["Uncalibrated"], axis=1) == y_te))
                acc_t = float(np.mean(np.argmax(preds["Temp_Scaling"], axis=1) == y_te))
                if acc_u != acc_t:
                    acc_preserved_all = False
            for m, p in preds.items():
                metrics[reg][m]["ece"].append(compute_ece(p, y_te))
                metrics[reg][m]["nll"].append(nll_loss(p, y_te))
                metrics[reg][m]["acc"].append(float(np.mean(np.argmax(p, axis=1) == y_te)))

    summary = {reg: {} for reg in ["iid", "shifted"]}
    for reg in ["iid", "shifted"]:
        for m in methods:
            summary[reg][m] = {
                "mean_ece": round(float(np.mean(metrics[reg][m]["ece"])), 4),
                "std_ece": round(float(np.std(metrics[reg][m]["ece"], ddof=1)), 4),
                "mean_nll": round(float(np.mean(metrics[reg][m]["nll"])), 4),
                "mean_acc": round(float(np.mean(metrics[reg][m]["acc"])), 4),
            }

    iid_u = summary["iid"]["Uncalibrated"]
    iid_t = summary["iid"]["Temp_Scaling"]
    iid_h = summary["iid"]["Hist_Binning"]
    sh_t = summary["shifted"]["Temp_Scaling"]
    ece_cut_pct = (iid_u["mean_ece"] - iid_t["mean_ece"]) / max(iid_u["mean_ece"], 1e-9) * 100.0
    shift_ratio = sh_t["mean_ece"] / max(iid_t["mean_ece"], 1e-9)

    res = {
        "seeds": seeds,
        "mean_fitted_temperature": round(float(np.mean(t_opts)), 3),
        "summary": summary,
        "derived_metrics": {
            "h1_temp_ece_cut_pct_iid": round(ece_cut_pct, 2),
            "h1_acc_preserved_exact_all_seeds": acc_preserved_all,
            "h1_temp_beats_hist_nll": bool(iid_t["mean_nll"] < iid_h["mean_nll"]),
            "h2_temp_ece_shift_over_iid_ratio": round(shift_ratio, 2),
        },
    }

    if out_dir is not None:
        (out_dir / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=150)
        colors = ["#e75a4b", "#28b463", "#2e86c1", "#f39c12"]
        labels = ["Uncalibrated", "Temp\nScaling", "Vector\nScaling", "Hist\nBinning"]
        for ax, reg, title in [(axes[0], "iid", "i.i.d. Overconfident Logits (ECE)"), (axes[1], "shifted", "Noise-Shifted OOD Test Set (ECE)")]:
            means = [summary[reg][m]["mean_ece"] for m in methods]
            stds = [summary[reg][m]["std_ece"] for m in methods]
            bars = ax.bar(labels, means, yerr=stds, capsize=5, color=colors, width=0.58)
            ax.set_title(title, fontsize=11)
            ax.set_ylabel("Expected Calibration Error (mean ± SD)")
            ax.set_ylim(0, max(means) * 1.3 + 0.015)
            ax.grid(axis="y", alpha=0.25)
            for bar, mv, sv in zip(bars, means, stds):
                ax.text(bar.get_x() + bar.get_width() / 2, mv + sv + max(means) * 0.035, f"{mv:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        fig.suptitle(f"P11 Post-Hoc Calibration ECE under i.i.d. vs Distribution Shift ({seeds} Seeds, V3)", fontsize=12, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
        plt.close(fig)
    return res


def run_self_tests() -> int:
    rng = np.random.default_rng(7)
    z, y = generate_logits(rng, 400)
    t = fit_temperature(z, y)
    assert 1.8 < t < 3.6, f"Expected T* ~ 2.6, got {t}"
    assert np.all(np.argmax(softmax(z), axis=1) == np.argmax(softmax(z / t), axis=1))
    print(f"calib_lab self-test: PASS (t_opt={t:.3f})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=12)
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    res = run_experiment(args.seeds, Path(__file__).resolve().parent)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
