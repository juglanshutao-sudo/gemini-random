"""Linear-Chain Conditional Random Field (Forward-Backward, Viterbi, L2 Training)."""
from __future__ import annotations

import argparse
import json
from typing import List, Tuple

import numpy as np


def logsumexp(a: np.ndarray, axis: int | None = None) -> np.ndarray:
    m = np.max(a, axis=axis, keepdims=True)
    res = m + np.log(np.sum(np.exp(a - m), axis=axis, keepdims=True))
    return np.squeeze(res, axis=axis) if axis is not None else float(res.item())


class LinearChainCRF:
    """First-order linear-chain CRF with exact log-space inference and L2 NLL gradients."""

    def __init__(self, n_labels: int, n_features: int, l2_reg: float = 1e-2) -> None:
        self.K = n_labels
        self.D = n_features
        self.l2_reg = l2_reg
        self.W = np.zeros((n_labels, n_features), dtype=np.float64)
        self.T = np.zeros((n_labels, n_labels), dtype=np.float64)
        self.start = np.zeros(n_labels, dtype=np.float64)
        self.end = np.zeros(n_labels, dtype=np.float64)

    def emissions(self, X: np.ndarray) -> np.ndarray:
        return X @ self.W.T  # (L, K)

    def forward_backward(self, X: np.ndarray) -> Tuple[float, np.ndarray, np.ndarray]:
        L = X.shape[0]
        emit = self.emissions(X)
        alpha = np.full((L, self.K), -np.inf, dtype=np.float64)
        alpha[0] = self.start + emit[0]
        for t in range(1, L):
            scores = alpha[t - 1][:, None] + self.T + emit[t][None, :]
            alpha[t] = logsumexp(scores, axis=0)
        log_z = float(logsumexp(alpha[L - 1] + self.end))

        beta = np.full((L, self.K), -np.inf, dtype=np.float64)
        beta[L - 1] = self.end
        for t in range(L - 2, -1, -1):
            scores = self.T + emit[t + 1][None, :] + beta[t + 1][None, :]
            beta[t] = logsumexp(scores, axis=1)

        node_marg = np.exp(alpha + beta - log_z)
        edge_marg = np.zeros((max(L - 1, 0), self.K, self.K), dtype=np.float64)
        for t in range(L - 1):
            log_e = alpha[t][:, None] + self.T + emit[t + 1][None, :] + beta[t + 1][None, :] - log_z
            edge_marg[t] = np.exp(log_e)
        return log_z, node_marg, edge_marg

    def viterbi(self, X: np.ndarray) -> Tuple[List[int], float]:
        L = X.shape[0]
        emit = self.emissions(X)
        dp = np.full((L, self.K), -np.inf, dtype=np.float64)
        bp = np.zeros((L, self.K), dtype=np.int64)
        dp[0] = self.start + emit[0]
        for t in range(1, L):
            scores = dp[t - 1][:, None] + self.T
            bp[t] = np.argmax(scores, axis=0)
            dp[t] = np.max(scores, axis=0) + emit[t]
        final_scores = dp[L - 1] + self.end
        last = int(np.argmax(final_scores))
        best_score = float(final_scores[last])
        path = [0] * L
        path[L - 1] = last
        for t in range(L - 1, 0, -1):
            path[t - 1] = int(bp[t, path[t]])
        return path, best_score

    def sequence_score(self, X: np.ndarray, y: np.ndarray) -> float:
        emit = self.emissions(X)
        s = float(self.start[y[0]] + emit[0, y[0]])
        for t in range(1, len(y)):
            s += float(self.T[y[t - 1], y[t]] + emit[t, y[t]])
        s += float(self.end[y[-1]])
        return s

    def loss_and_grad(self, dataset: List[Tuple[np.ndarray, np.ndarray]]):
        gW = np.zeros_like(self.W)
        gT = np.zeros_like(self.T)
        gS = np.zeros_like(self.start)
        gE = np.zeros_like(self.end)
        loss = 0.0
        for X, y in dataset:
            log_z, node_m, edge_m = self.forward_backward(X)
            loss += log_z - self.sequence_score(X, y)
            gS += node_m[0]
            gS[y[0]] -= 1.0
            gE += node_m[-1]
            gE[y[-1]] -= 1.0
            gW += node_m.T @ X
            for t in range(len(y)):
                gW[y[t]] -= X[t]
            gT += edge_m.sum(axis=0)
            for t in range(len(y) - 1):
                gT[y[t], y[t + 1]] -= 1.0
        loss += 0.5 * self.l2_reg * (
            float(np.sum(self.W ** 2))
            + float(np.sum(self.T ** 2))
            + float(np.sum(self.start ** 2))
            + float(np.sum(self.end ** 2))
        )
        gW += self.l2_reg * self.W
        gT += self.l2_reg * self.T
        gS += self.l2_reg * self.start
        gE += self.l2_reg * self.end
        return loss, (gW, gT, gS, gE)

    def fit(self, dataset: List[Tuple[np.ndarray, np.ndarray]], lr: float = 0.1, epochs: int = 80) -> List[float]:
        hist = []
        for _ in range(epochs):
            loss, (gW, gT, gS, gE) = self.loss_and_grad(dataset)
            hist.append(loss)
            self.W -= lr * gW / max(len(dataset), 1)
            self.T -= lr * gT / max(len(dataset), 1)
            self.start -= lr * gS / max(len(dataset), 1)
            self.end -= lr * gE / max(len(dataset), 1)
        return hist


def main() -> None:
    ap = argparse.ArgumentParser(description="Linear-Chain CRF Simulator")
    ap.add_argument("--epochs", type=int, default=60)
    args = ap.parse_args()
    rng = np.random.default_rng(42)
    ds = []
    for _ in range(24):
        y = np.array([0, 1, 2, 0, 1, 2])
        X = np.eye(3)[y] + rng.normal(0, 0.25, size=(6, 3))
        ds.append((X, y))
    crf = LinearChainCRF(n_labels=3, n_features=3, l2_reg=1e-2)
    hist = crf.fit(ds, lr=0.4, epochs=args.epochs)
    pred, _ = crf.viterbi(ds[0][0])
    print(json.dumps({"loss_start": hist[0], "loss_end": hist[-1], "sample_pred": pred}, indent=2))


if __name__ == "__main__":
    main()
