#!/usr/bin/env python3
"""Structured vs Unstructured Magnitude Pruning Lab (Batch 5 P11 - Exploratory R&D)
Refutable Hypotheses:
  H1 (Iterative vs One-Shot & Random): On a 3-class nonlinear spiral dataset (2-layer NumPy MLP,
     10 seeds), Iterative Magnitude Pruning (IMP, 4 rounds with fine-tuning) retains >= 95% of
     dense test accuracy at 80% weight sparsity, while beating One-Shot Magnitude Pruning by >= 5pp
     and Random Pruning by >= 15pp.
  H2 (Structured vs Unstructured): Structured hidden-neuron L2 pruning at 50% hidden-unit sparsity
     degrades test accuracy by >= 3pp more than unstructured weight pruning at identical 50%
     weight sparsity.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def make_spirals(n_per_class: int = 120, n_classes: int = 3, seed: int = 0) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    X = np.zeros((n_per_class * n_classes, 2))
    y = np.zeros(n_per_class * n_classes, dtype=int)
    for c in range(n_classes):
        ix = range(n_per_class * c, n_per_class * (c + 1))
        r = np.linspace(0.05, 1.0, n_per_class)
        t = np.linspace(c * 4.0, (c + 1) * 4.0, n_per_class) + rng.normal(0, 0.25, n_per_class)
        X[ix] = np.c_[r * np.sin(t), r * np.cos(t)]
        y[ix] = c
    perm = rng.permutation(len(y))
    return X[perm], y[perm]


class TwoLayerMLP:
    def __init__(self, in_dim: int = 2, hidden: int = 48, out_dim: int = 3, seed: int = 0) -> None:
        rng = np.random.default_rng(seed)
        self.W1 = rng.normal(0, math.sqrt(2.0 / in_dim), (in_dim, hidden))
        self.b1 = np.zeros((1, hidden))
        self.W2 = rng.normal(0, math.sqrt(2.0 / hidden), (hidden, out_dim))
        self.b2 = np.zeros((1, out_dim))
        self.M1 = np.ones_like(self.W1)
        self.M2 = np.ones_like(self.W2)

    def copy(self) -> "TwoLayerMLP":
        m = TwoLayerMLP.__new__(TwoLayerMLP)
        m.W1, m.b1, m.W2, m.b2 = self.W1.copy(), self.b1.copy(), self.W2.copy(), self.b2.copy()
        m.M1, m.M2 = self.M1.copy(), self.M2.copy()
        return m

    def forward(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        h = np.maximum(0.0, X @ (self.W1 * self.M1) + self.b1)
        logits = h @ (self.W2 * self.M2) + self.b2
        logits -= logits.max(axis=1, keepdims=True)
        exp = np.exp(logits)
        probs = exp / exp.sum(axis=1, keepdims=True)
        return h, probs

    def accuracy(self, X: np.ndarray, y: np.ndarray) -> float:
        _, probs = self.forward(X)
        return float((probs.argmax(axis=1) == y).mean())

    def train(self, X: np.ndarray, y: np.ndarray, epochs: int = 300, lr: float = 0.25, wd: float = 1e-4) -> None:
        n = len(y)
        for _ in range(epochs):
            h, probs = self.forward(X)
            dlogits = probs.copy()
            dlogits[np.arange(n), y] -= 1.0
            dlogits /= n
            dW2 = (h.T @ dlogits + wd * self.W2) * self.M2
            db2 = dlogits.sum(axis=0, keepdims=True)
            dh = dlogits @ (self.W2 * self.M2).T
            dh[h <= 0] = 0.0
            dW1 = (X.T @ dh + wd * self.W1) * self.M1
            db1 = dh.sum(axis=0, keepdims=True)
            self.W1 -= lr * dW1
            self.b1 -= lr * db1
            self.W2 -= lr * dW2
            self.b2 -= lr * db2


def apply_unstructured_magnitude(m: TwoLayerMLP, target_sparsity: float) -> None:
    scores = np.concatenate([np.abs(m.W1 * m.M1).ravel(), np.abs(m.W2 * m.M2).ravel()])
    k = int(round(target_sparsity * len(scores)))
    if k <= 0:
        return
    thresh = np.partition(scores, k - 1)[k - 1]
    flat = np.concatenate([(np.abs(m.W1 * m.M1)).ravel(), (np.abs(m.W2 * m.M2)).ravel()])
    order = np.argsort(flat)
    mask = np.ones_like(flat)
    mask[order[:k]] = 0.0
    n1 = m.W1.size
    m.M1 = mask[:n1].reshape(m.W1.shape)
    m.M2 = mask[n1:].reshape(m.W2.shape)
    m.W1 *= m.M1
    m.W2 *= m.M2


def apply_random_pruning(m: TwoLayerMLP, target_sparsity: float, seed: int) -> None:
    rng = np.random.default_rng(seed)
    total = m.W1.size + m.W2.size
    k = int(round(target_sparsity * total))
    mask = np.ones(total)
    mask[rng.choice(total, size=k, replace=False)] = 0.0
    n1 = m.W1.size
    m.M1 = mask[:n1].reshape(m.W1.shape)
    m.M2 = mask[n1:].reshape(m.W2.shape)
    m.W1 *= m.M1
    m.W2 *= m.M2


def apply_structured_neuron_pruning(m: TwoLayerMLP, target_sparsity: float) -> None:
    hidden = m.W1.shape[1]
    k = int(round(target_sparsity * hidden))
    norms = np.linalg.norm(m.W1, axis=0) * np.linalg.norm(m.W2, axis=1)
    prune_idx = np.argsort(norms)[:k]
    m.M1[:, prune_idx] = 0.0
    m.M2[prune_idx, :] = 0.0
    m.W1 *= m.M1
    m.W2 *= m.M2
    m.b1[:, prune_idx] = 0.0


def run_benchmark(seeds: int = 10) -> Dict:
    sparsities = [0.0, 0.3, 0.5, 0.7, 0.8, 0.9]
    methods = ["IMP", "OneShot_FT", "OneShot_NoFT", "Random_FT", "Structured_FT"]
    curves: Dict[str, Dict[float, List[float]]] = {k: {s: [] for s in sparsities} for k in methods}

    for seed in range(seeds):
        X, y = make_spirals(120, 3, seed=100 + seed)
        Xtr, ytr, Xte, yte = X[:240], y[:240], X[240:], y[240:]
        base = TwoLayerMLP(2, 48, 3, seed=200 + seed)
        base.train(Xtr, ytr, epochs=320, lr=0.28)
        dense_acc = base.accuracy(Xte, yte)
        for k in methods:
            curves[k][0.0].append(dense_acc)

        for sp in sparsities[1:]:
            # One-Shot without fine-tuning
            m_noft = base.copy()
            apply_unstructured_magnitude(m_noft, sp)
            curves["OneShot_NoFT"][sp].append(m_noft.accuracy(Xte, yte))

            # One-Shot with fine-tuning
            m_os = m_noft.copy()
            m_os.train(Xtr, ytr, epochs=120, lr=0.20)
            curves["OneShot_FT"][sp].append(m_os.accuracy(Xte, yte))

            # Iterative Magnitude Pruning (4 rounds)
            m_imp = base.copy()
            for r in range(1, 5):
                cur_sp = 1.0 - (1.0 - sp) ** (r / 4.0)
                apply_unstructured_magnitude(m_imp, cur_sp)
                m_imp.train(Xtr, ytr, epochs=60, lr=0.20)
            curves["IMP"][sp].append(m_imp.accuracy(Xte, yte))

            # Random Pruning + fine-tuning
            m_rand = base.copy()
            apply_random_pruning(m_rand, sp, seed=300 + seed * 10 + int(sp * 100))
            m_rand.train(Xtr, ytr, epochs=120, lr=0.20)
            curves["Random_FT"][sp].append(m_rand.accuracy(Xte, yte))

            # Structured Neuron Pruning + fine-tuning
            m_str = base.copy()
            apply_structured_neuron_pruning(m_str, sp)
            m_str.train(Xtr, ytr, epochs=120, lr=0.20)
            curves["Structured_FT"][sp].append(m_str.accuracy(Xte, yte))

    summary = {"seeds": seeds, "sparsities": sparsities, "methods": {}}
    for k in methods:
        summary["methods"][k] = {
            str(s): {"mean": round(float(np.mean(curves[k][s])), 4), "std": round(float(np.std(curves[k][s])), 4)}
            for s in sparsities
        }

    out_dir = Path("results")
    out_dir.mkdir(exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(8.2, 4.8), dpi=130)
    styles = {
        "IMP": ("#2563eb", "o-", "Iterative Magnitude Pruning (IMP)"),
        "OneShot_FT": ("#059669", "s--", "One-Shot Magnitude + FT"),
        "OneShot_NoFT": ("#94a3b8", "x:", "One-Shot Magnitude (No FT)"),
        "Random_FT": ("#dc2626", "^--", "Random Pruning + FT"),
        "Structured_FT": ("#d97706", "d-", "Structured Neuron Pruning + FT"),
    }
    for k, (col, fmt, lbl) in styles.items():
        ys = [summary["methods"][k][str(s)]["mean"] * 100 for s in sparsities]
        es = [summary["methods"][k][str(s)]["std"] * 100 for s in sparsities]
        ax.errorbar([s * 100 for s in sparsities], ys, yerr=es, fmt=fmt, color=col, label=lbl, capsize=3, lw=2)
    ax.set_xlabel("Sparsity (%)")
    ax.set_ylabel("Test Accuracy (%)")
    ax.set_title(f"MLP Pruning Accuracy vs Sparsity (3-Class Spirals, {seeds} Seeds)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.5, loc="lower left")
    fig.tight_layout()
    fig.savefig(out_dir / "pruning_benchmark.png")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_benchmark(10), indent=2))
