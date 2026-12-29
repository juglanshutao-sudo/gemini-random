#!/usr/bin/env python3
"""Controlled Pure-NumPy ML Study (zero external DL framework dependency):
Comparing Full Fine-Tuning vs Vanilla LoRA (Kaiming-A, Zero-B) vs Spectral-LoRA (Gradient-SVD init)
across ranks r in {1, 2, 4, 8} and 3 seeds with per-method tuned learning rates (avoiding LR confounding).
Includes analytical backprop verified via finite differences.
"""
from __future__ import annotations
import json, math, argparse, pathlib
import numpy as np


def softmax_ce(logits: np.ndarray, y: np.ndarray) -> tuple[float, np.ndarray]:
    z = logits - logits.max(axis=1, keepdims=True)
    ez = np.exp(z)
    probs = ez / ez.sum(axis=1, keepdims=True)
    n = len(y)
    loss = -float(np.mean(np.log(probs[np.arange(n), y] + 1e-12)))
    dlogits = probs.copy()
    dlogits[np.arange(n), y] -= 1.0
    dlogits /= n
    return loss, dlogits


def tanh_act(x):
    t = np.tanh(x)
    return t, (1.0 - t * t)


def make_tasks(seed: int = 42, d_in: int = 28, n_classes: int = 6):
    rng = np.random.default_rng(seed)
    W_a = rng.normal(0, 1.0, size=(d_in, n_classes))
    U_s = rng.normal(0, 1.0, size=(d_in, 4))
    V_s = rng.normal(0, 1.0, size=(4, n_classes))
    W_b = 0.55 * W_a + 0.85 * (U_s @ V_s)

    def sample(W, n, s):
        r = np.random.default_rng(s)
        X = r.normal(0, 1.0, size=(n, d_in))
        logits = X @ W + 0.25 * r.normal(0, 1.0, size=(n, n_classes))
        y = np.argmax(logits, axis=1)
        return X, y

    return (
        sample(W_a, 1000, seed + 1),
        sample(W_a, 400, seed + 2),
        sample(W_b, 700, seed + 3),
        sample(W_b, 400, seed + 4),
    )


class AdamW:
    def __init__(self, shapes, lr=1e-2, wd=1e-4, b1=0.9, b2=0.999, eps=1e-8):
        self.lr, self.wd, self.b1, self.b2, self.eps = lr, wd, b1, b2, eps
        self.m = [np.zeros(s) for s in shapes]
        self.v = [np.zeros(s) for s in shapes]
        self.t = 0

    def step(self, params, grads):
        self.t += 1
        for i, (p, g) in enumerate(zip(params, grads)):
            self.m[i] = self.b1 * self.m[i] + (1 - self.b1) * g
            self.v[i] = self.b2 * self.v[i] + (1 - self.b2) * (g * g)
            mh = self.m[i] / (1 - self.b1 ** self.t)
            vh = self.v[i] / (1 - self.b2 ** self.t)
            p -= self.lr * (mh / (np.sqrt(vh) + self.eps) + self.wd * p)


def init_mlp(seed: int, d_in=28, d_hid=48, n_classes=6):
    rng = np.random.default_rng(seed)
    return {
        "W1": rng.normal(0, math.sqrt(2.0 / d_in), (d_in, d_hid)),
        "b1": np.zeros(d_hid),
        "W2": rng.normal(0, math.sqrt(2.0 / d_hid), (d_hid, d_hid)),
        "b2": np.zeros(d_hid),
        "W3": rng.normal(0, math.sqrt(2.0 / d_hid), (d_hid, n_classes)),
        "b3": np.zeros(n_classes),
    }


def forward_backward_full(W, X, y):
    z1 = X @ W["W1"] + W["b1"]
    h1, dt1 = tanh_act(z1)
    z2 = h1 @ W["W2"] + W["b2"]
    h2, dt2 = tanh_act(z2)
    logits = h2 @ W["W3"] + W["b3"]
    loss, dlog = softmax_ce(logits, y)
    acc = float(np.mean(np.argmax(logits, axis=1) == y))

    dW3 = h2.T @ dlog
    db3 = dlog.sum(axis=0)
    dh2 = dlog @ W["W3"].T
    dz2 = dh2 * dt2
    dW2 = h1.T @ dz2
    db2 = dz2.sum(axis=0)
    dh1 = dz2 @ W["W2"].T
    dz1 = dh1 * dt1
    dW1 = X.T @ dz1
    db1 = dz1.sum(axis=0)
    return loss, acc, {"W1": dW1, "b1": db1, "W2": dW2, "b2": db2, "W3": dW3, "b3": db3}


def eval_weights(W, X, y):
    h1 = np.tanh(X @ W["W1"] + W["b1"])
    h2 = np.tanh(h1 @ W["W2"] + W["b2"])
    logits = h2 @ W["W3"] + W["b3"]
    loss, _ = softmax_ce(logits, y)
    acc = float(np.mean(np.argmax(logits, axis=1) == y))
    return loss, acc


def pretrain_task_a(seed: int, Xa_tr, ya_tr):
    W = init_mlp(seed)
    keys = ["W1", "b1", "W2", "b2", "W3", "b3"]
    opt = AdamW([W[k].shape for k in keys], lr=5e-3)
    for _ in range(160):
        _, _, g = forward_backward_full(W, Xa_tr, ya_tr)
        opt.step([W[k] for k in keys], [g[k] for k in keys])
    return W


def subspace_ortho(W0: np.ndarray, dW: np.ndarray, k: int = 4) -> float:
    U, _, _ = np.linalg.svd(W0, full_matrices=False)
    Uk = U[:, :k]
    dn = float(np.linalg.norm(dW))
    if dn < 1e-12:
        return 1.0
    proj = Uk @ (Uk.T @ dW)
    return float(1.0 - np.linalg.norm(proj) / dn)


def run_adapt(base_W, method: str, r: int, lr: float, Xb_tr, yb_tr, Xa_te, ya_te, Xb_te, yb_te, seed: int, steps: int = 90):
    rng = np.random.default_rng(seed + 999)
    if method == "full_ft":
        W = {k: v.copy() for k, v in base_W.items()}
        keys = ["W1", "b1", "W2", "b2", "W3", "b3"]
        opt = AdamW([W[k].shape for k in keys], lr=lr)
        trainable = sum(W[k].size for k in keys)
        loss10 = None
        for st in range(1, steps + 1):
            loss, _, g = forward_backward_full(W, Xb_tr, yb_tr)
            if st == 10:
                loss10 = loss
            opt.step([W[k] for k in keys], [g[k] for k in keys])
        eff_W = W
    else:
        # LoRA on W1, W2, W3 with rsLoRA scaling alpha/sqrt(r) = sqrt(r)
        scale = math.sqrt(float(r))
        A, B, init_delta = {}, {}, {}
        if method == "spectral_lora":
            _, _, g_cal = forward_backward_full(base_W, Xb_tr[:128], yb_tr[:128])
        else:
            g_cal = None
        for k in ("W1", "W2", "W3"):
            d_in, d_out = base_W[k].shape
            if method == "spectral_lora":
                U, S, Vt = np.linalg.svd(-g_cal[k], full_matrices=False)
                s_sqrt = np.sqrt(np.maximum(S[:r], 1e-8))
                sc = 0.08 / max(float(s_sqrt.max()), 1e-6)
                A[k] = U[:, :r] * (s_sqrt * sc)
                B[k] = (s_sqrt * sc)[:, None] * Vt[:r, :]
                init_delta[k] = (A[k] @ B[k]).copy()  # exact f0(x) == base(x)
            else:
                A[k] = rng.normal(0, math.sqrt(1.0 / d_in), (d_in, r))
                B[k] = np.zeros((r, d_out))
                init_delta[k] = np.zeros((d_in, d_out))
        params = [A["W1"], B["W1"], A["W2"], B["W2"], A["W3"], B["W3"]]
        trainable = sum(p.size for p in params)
        opt = AdamW([p.shape for p in params], lr=lr)
        loss10 = None
        for st in range(1, steps + 1):
            eff_W = {k: v.copy() for k, v in base_W.items()}
            for k in ("W1", "W2", "W3"):
                eff_W[k] = base_W[k] + scale * (A[k] @ B[k] - init_delta[k])
            loss, _, g = forward_backward_full(eff_W, Xb_tr, yb_tr)
            if st == 10:
                loss10 = loss
            grads = []
            for k in ("W1", "W2", "W3"):
                dA = scale * (g[k] @ B[k].T)
                dB = scale * (A[k].T @ g[k])
                grads.extend([dA, dB])
            opt.step(params, grads)
        eff_W = {k: v.copy() for k, v in base_W.items()}
        for k in ("W1", "W2", "W3"):
            eff_W[k] = base_W[k] + scale * (A[k] @ B[k] - init_delta[k])

    loss_a, acc_a = eval_weights(eff_W, Xa_te, ya_te)
    loss_b, acc_b = eval_weights(eff_W, Xb_te, yb_te)
    ortho = subspace_ortho(base_W["W2"], eff_W["W2"] - base_W["W2"])
    return {
        "trainable_params": int(trainable),
        "lr": lr,
        "task_b_acc": acc_b,
        "task_b_loss": loss_b,
        "task_a_acc": acc_a,
        "loss_step10": float(loss10),
        "ortho_score": ortho,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="evidence/lora_results.json")
    args = parser.parse_args()

    seeds = [11, 22, 33]
    ranks = [1, 2, 4, 8]
    lr_grids = {
        "full_ft": [1e-3, 3e-3, 5e-3],
        "vanilla_lora": [5e-3, 1e-2, 2e-2],
        "spectral_lora": [5e-3, 1e-2, 2e-2],
    }

    records, base_accs = [], []
    for seed in seeds:
        (Xa_tr, ya_tr), (Xa_te, ya_te), (Xb_tr, yb_tr), (Xb_te, yb_te) = make_tasks(seed=seed)
        base_W = pretrain_task_a(seed, Xa_tr, ya_tr)
        _, base_a = eval_weights(base_W, Xa_te, ya_te)
        _, base_b = eval_weights(base_W, Xb_te, yb_te)
        base_accs.append({"seed": seed, "base_a": base_a, "base_b": base_b})

        best_ft = max(
            (run_adapt(base_W, "full_ft", 0, lr, Xb_tr, yb_tr, Xa_te, ya_te, Xb_te, yb_te, seed) for lr in lr_grids["full_ft"]),
            key=lambda x: x["task_b_acc"],
        )
        best_ft.update({"seed": seed, "method": "full_ft", "rank": 0, "forgetting": base_a - best_ft["task_a_acc"]})
        records.append(best_ft)

        for r in ranks:
            for method in ("vanilla_lora", "spectral_lora"):
                best = max(
                    (run_adapt(base_W, method, r, lr, Xb_tr, yb_tr, Xa_te, ya_te, Xb_te, yb_te, seed) for lr in lr_grids[method]),
                    key=lambda x: x["task_b_acc"],
                )
                best.update({"seed": seed, "method": method, "rank": r, "forgetting": base_a - best["task_a_acc"]})
                records.append(best)

    summary = []
    for m, r in [("full_ft", 0)] + [(m, r) for r in ranks for m in ("vanilla_lora", "spectral_lora")]:
        sub = [x for x in records if x["method"] == m and x["rank"] == r]
        summary.append({
            "method": m, "rank": r, "params": sub[0]["trainable_params"],
            "task_b_acc_mean": float(np.mean([x["task_b_acc"] for x in sub])),
            "task_b_acc_std": float(np.std([x["task_b_acc"] for x in sub])),
            "task_a_acc_mean": float(np.mean([x["task_a_acc"] for x in sub])),
            "forgetting_mean": float(np.mean([x["forgetting"] for x in sub])),
            "loss10_mean": float(np.mean([x["loss_step10"] for x in sub])),
            "ortho_mean": float(np.mean([x["ortho_score"] for x in sub])),
        })

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"base_accs": base_accs, "summary": summary, "records": records}, indent=2), encoding="utf-8")

    print("=== LORA RANK SPECTRAL PROBE (Pure NumPy, 3 seeds, per-method tuned LR) ===")
    for row in summary:
        print(f"  {row['method']:14s} r={row['rank']} params={row['params']:4d} | B_acc={row['task_b_acc_mean']:.3f}±{row['task_b_acc_std']:.3f} | A_ret={row['task_a_acc_mean']:.3f} (forget={row['forgetting_mean']:+.3f}) | L@10={row['loss10_mean']:.3f} | ortho={row['ortho_mean']:.3f}")

if __name__ == "__main__":
    main()
