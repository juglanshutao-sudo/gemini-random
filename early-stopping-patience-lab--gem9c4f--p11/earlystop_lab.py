#!/usr/bin/env python3
"""
P11 Exploratory R&D: Overfitting Dynamics & Early Stopping Patience under Label Noise (0% vs 20%).
V3 Methodological Upgrade: Mini-batch SGD (batch_size=32, lr=0.12, hidden=64, max_epochs=200) so the MLP
converges cleanly on 0% noise and genuinely enters the overfitting regime on 20% noisy labels.
Refutable Hypotheses (12 seeds, 2-layer ReLU MLP on 16D synthetic classification, N_tr=450, N_val=250, N_te=1200):
- H1: Under 20% symmetric training label noise, Early Stopping (Patience=10) cuts test BCE loss by >= 20%
      and raises clean test accuracy by >= +3.0 pp over Fixed_200_Epochs while using <= 50% of training epochs.
- H2: Aggressive Patience=3 stops prematurely on clean data (0% noise), trailing Fixed_200_Epochs on clean test
      accuracy by >= 1.5 pp, whereas L2_Weight_Decay (lambda=0.05) matches or beats Patience=10 on noisy data.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))


def bce_loss(y: np.ndarray, p: np.ndarray) -> float:
    pc = np.clip(p, 1e-7, 1.0 - 1e-7)
    return float(-np.mean(y * np.log(pc) + (1.0 - y) * np.log(1.0 - pc)))


def make_dataset(rng: np.random.Generator, n: int, d: int = 16, flip_rate: float = 0.0):
    x = rng.normal(0.0, 1.0, size=(n, d))
    score = 1.4 * x[:, 0] - 1.2 * x[:, 1] + 0.9 * (x[:, 2] * x[:, 3]) - 0.8 * (x[:, 4] ** 2 - 1.0) + 0.7 * x[:, 5]
    y_clean = (score + rng.normal(0.0, 0.45, size=n) > 0.0).astype(float)
    y = y_clean.copy()
    if flip_rate > 0.0:
        flip = rng.random(n) < flip_rate
        y[flip] = 1.0 - y[flip]
    return x, y, y_clean


def train_mlp(
    x_tr, y_tr, x_va, y_va, x_te, y_te,
    seed: int,
    max_epochs: int = 200,
    patience: int | None = None,
    l2: float = 0.0,
    hidden: int = 64,
    lr: float = 0.12,
    batch_size: int = 32,
):
    rng = np.random.default_rng(seed)
    n, d = x_tr.shape
    w1 = rng.normal(0.0, np.sqrt(2.0 / d), size=(d, hidden))
    b1 = np.zeros(hidden)
    w2 = rng.normal(0.0, np.sqrt(1.0 / hidden), size=(hidden, 1))
    b2 = np.zeros(1)

    def forward(x):
        h_pre = x @ w1 + b1
        h = np.maximum(0.0, h_pre)
        p = sigmoid((h @ w2 + b2).ravel())
        return h_pre, h, p

    best_val = float("inf")
    best_params = (w1.copy(), b1.copy(), w2.copy(), b2.copy())
    wait = 0
    epochs_run = 0

    for ep in range(1, max_epochs + 1):
        epochs_run = ep
        perm = rng.permutation(n)
        for start in range(0, n, batch_size):
            idx = perm[start:start + batch_size]
            xb, yb = x_tr[idx], y_tr[idx]
            nb = len(idx)
            h_pre, h, p = forward(xb)
            dz2 = ((p - yb) / nb)[:, None]
            gw2 = h.T @ dz2 + l2 * w2
            gb2 = np.sum(dz2, axis=0)
            dh = dz2 @ w2.T
            dh[h_pre <= 0.0] = 0.0
            gw1 = xb.T @ dh + l2 * w1
            gb1 = np.sum(dh, axis=0)
            w1 -= lr * gw1
            b1 -= lr * gb1
            w2 -= lr * gw2
            b2 -= lr * gb2

        if patience is not None:
            _, _, p_va = forward(x_va)
            vloss = bce_loss(y_va, p_va)
            if vloss < best_val - 1e-4:
                best_val = vloss
                best_params = (w1.copy(), b1.copy(), w2.copy(), b2.copy())
                wait = 0
            else:
                wait += 1
                if wait >= patience:
                    break

    if patience is not None:
        w1, b1, w2, b2 = best_params
    _, _, p_te = forward(x_te)
    return {
        "test_loss": bce_loss(y_te, p_te),
        "test_acc": float(np.mean((p_te >= 0.5) == y_te)) * 100.0,
        "epochs": epochs_run,
    }


def run_experiment(seeds: int = 12, out_dir: Path | None = None) -> dict:
    methods = ["Fixed_200", "EarlyStop_P3", "EarlyStop_P10", "L2_WeightDecay"]
    store = {reg: {m: {"loss": [], "acc": [], "ep": []} for m in methods} for reg in ["clean_0pct", "noisy_20pct"]}

    for s in range(seeds):
        for reg_idx, (reg, flip) in enumerate([("clean_0pct", 0.0), ("noisy_20pct", 0.20)]):
            rng = np.random.default_rng(11000 + s * 10 + reg_idx)
            x_tr, y_tr, _ = make_dataset(rng, 450, flip_rate=flip)
            x_va, y_va, _ = make_dataset(rng, 250, flip_rate=flip)
            x_te, _, y_te_clean = make_dataset(rng, 1200, flip_rate=0.0)

            cfgs = [
                ("Fixed_200", None, 0.0),
                ("EarlyStop_P3", 3, 0.0),
                ("EarlyStop_P10", 10, 0.0),
                ("L2_WeightDecay", None, 0.05),
            ]
            for name, pat, l2 in cfgs:
                m = train_mlp(x_tr, y_tr, x_va, y_va, x_te, y_te_clean, seed=5000 + s, patience=pat, l2=l2)
                store[reg][name]["loss"].append(m["test_loss"])
                store[reg][name]["acc"].append(m["test_acc"])
                store[reg][name]["ep"].append(m["epochs"])

    summary = {reg: {} for reg in ["clean_0pct", "noisy_20pct"]}
    for reg in ["clean_0pct", "noisy_20pct"]:
        for m in methods:
            summary[reg][m] = {
                "mean_test_loss": round(float(np.mean(store[reg][m]["loss"])), 4),
                "std_test_loss": round(float(np.std(store[reg][m]["loss"], ddof=1)), 4),
                "mean_test_acc_pct": round(float(np.mean(store[reg][m]["acc"])), 2),
                "std_test_acc_pct": round(float(np.std(store[reg][m]["acc"], ddof=1)), 2),
                "mean_epochs": round(float(np.mean(store[reg][m]["ep"])), 1),
            }

    n_fx = summary["noisy_20pct"]["Fixed_200"]
    n_p10 = summary["noisy_20pct"]["EarlyStop_P10"]
    c_fx = summary["clean_0pct"]["Fixed_200"]
    c_p3 = summary["clean_0pct"]["EarlyStop_P3"]
    res = {
        "seeds": seeds,
        "optimizer": "mini_batch_sgd(bs=32,lr=0.12,hidden=64)",
        "summary": summary,
        "derived_metrics": {
            "h1_noisy_p10_loss_cut_pct": round((n_fx["mean_test_loss"] - n_p10["mean_test_loss"]) / n_fx["mean_test_loss"] * 100.0, 2),
            "h1_noisy_p10_acc_gain_pp": round(n_p10["mean_test_acc_pct"] - n_fx["mean_test_acc_pct"], 2),
            "h1_noisy_p10_epoch_frac_pct": round(n_p10["mean_epochs"] / 200.0 * 100.0, 1),
            "h2_clean_p3_minus_fixed_acc_pp": round(c_p3["mean_test_acc_pct"] - c_fx["mean_test_acc_pct"], 2),
            "h2_noisy_l2_minus_p10_acc_pp": round(summary["noisy_20pct"]["L2_WeightDecay"]["mean_test_acc_pct"] - n_p10["mean_test_acc_pct"], 2),
        },
    }

    if out_dir is not None:
        (out_dir / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.6), dpi=150)
        labels = ["Fixed\n200 ep", "EarlyStop\nP=3", "EarlyStop\nP=10", "L2 Decay\n(0.05)"]
        colors = ["#e75a4b", "#f39c12", "#28b463", "#2e86c1"]
        for ax, reg, title in [(axes[0], "clean_0pct", "Clean Labels (0% Noise) — Test Accuracy"), (axes[1], "noisy_20pct", "Noisy Labels (20% Flip) — Clean Test Accuracy")]:
            means = [summary[reg][m]["mean_test_acc_pct"] for m in methods]
            stds = [summary[reg][m]["std_test_acc_pct"] for m in methods]
            eps = [summary[reg][m]["mean_epochs"] for m in methods]
            xl = [f"{lb}\n({ep:.0f} ep)" for lb, ep in zip(labels, eps)]
            bars = ax.bar(xl, means, yerr=stds, capsize=5, color=colors, width=0.56)
            ax.set_title(title, fontsize=11)
            ax.set_ylabel("Clean Test Accuracy (%)")
            ax.set_ylim(55, 102)
            ax.grid(axis="y", alpha=0.25)
            for bar, mv, sv in zip(bars, means, stds):
                ax.text(bar.get_x() + bar.get_width() / 2, mv + sv + 1.0, f"{mv:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
        fig.suptitle(f"P11 Early Stopping Patience vs Weight Decay (Mini-Batch SGD, {seeds} Seeds)", fontsize=12, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
        plt.close(fig)
    return res


def run_self_tests() -> int:
    rng = np.random.default_rng(1)
    x_tr, y_tr, _ = make_dataset(rng, 200)
    x_va, y_va, _ = make_dataset(rng, 100)
    x_te, _, y_te = make_dataset(rng, 200)
    m = train_mlp(x_tr, y_tr, x_va, y_va, x_te, y_te, seed=9, max_epochs=80, patience=5)
    assert 50.0 < m["test_acc"] <= 100.0
    print(f"earlystop_lab self-test: PASS (acc={m['test_acc']:.1f}%, ep={m['epochs']})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=12)
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    print(json.dumps(run_experiment(args.seeds, Path(__file__).resolve().parent), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
