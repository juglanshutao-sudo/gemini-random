import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def quant_dequant_group(W, bits, group_size=None):
    qmax = (1 << (bits - 1)) - 1
    d_out, d_in = W.shape
    if group_size is None:
        s = np.max(np.abs(W), axis=1, keepdims=True) / max(qmax, 1)
        s = np.maximum(s, 1e-12)
        Q = np.clip(np.round(W / s), -qmax, qmax)
        return Q * s
    Wq = np.empty_like(W)
    for g0 in range(0, d_in, group_size):
        g1 = min(g0 + group_size, d_in)
        blk = W[:, g0:g1]
        s = np.max(np.abs(blk), axis=1, keepdims=True) / max(qmax, 1)
        s = np.maximum(s, 1e-12)
        Wq[:, g0:g1] = np.clip(np.round(blk / s), -qmax, qmax) * s
    return Wq

def awq_quant(W, X_cal, bits, group_size=64):
    # Activation-aware per-channel scaling search over alpha in [0, 1]
    act_scale = np.mean(np.abs(X_cal), axis=0)
    act_scale = np.maximum(act_scale, 1e-6)
    Y_ref = X_cal @ W.T
    best_mse = float("inf")
    best_Wq = None
    for alpha in np.linspace(0.0, 1.0, 11):
        s = act_scale ** alpha
        s = s / np.sqrt(np.max(s) * np.min(s))
        W_scaled = W * s[None, :]
        Wq_scaled = quant_dequant_group(W_scaled, bits, group_size)
        Wq = Wq_scaled / s[None, :]
        mse = float(np.mean((X_cal @ Wq.T - Y_ref) ** 2))
        if mse < best_mse:
            best_mse = mse
            best_Wq = Wq
    return best_Wq

def gptq_quant(W, X_cal, bits, group_size=64, damp=0.05):
    # Exact GPTQ (Frantar et al., ICLR 2023) with act-order & U @ U.T = H^{-1}
    d_out, d_in = W.shape
    N = X_cal.shape[0]
    H = (2.0 / N) * (X_cal.T @ X_cal)
    diag_mean = float(np.mean(np.diag(H)))
    H[np.arange(d_in), np.arange(d_in)] += damp * max(diag_mean, 1e-6)
    perm = np.argsort(np.diag(H))[::-1]
    inv_perm = np.argsort(perm)
    Hp = H[np.ix_(perm, perm)]
    U = np.linalg.inv(np.linalg.cholesky(Hp)).T  # Upper triangular: U @ U.T = Hp^{-1}
    qmax = (1 << (bits - 1)) - 1
    W_work = W[:, perm].copy()
    Wq_p = np.zeros_like(W_work)
    for g0 in range(0, d_in, group_size):
        g1 = min(g0 + group_size, d_in)
        blk = W_work[:, g0:g1]
        s = np.max(np.abs(blk), axis=1) / max(qmax, 1)
        s = np.maximum(s, 1e-12)
        for j in range(g0, g1):
            w_col = W_work[:, j]
            q_col = np.clip(np.round(w_col / s), -qmax, qmax) * s
            Wq_p[:, j] = q_col
            err = (w_col - q_col) / max(U[j, j], 1e-12)
            if j + 1 < d_in:
                W_work[:, j + 1:] -= np.outer(err, U[j, j + 1:])
    return Wq_p[:, inv_perm]

def eval_quant(W, Wq, X_test):
    Y_ref = X_test @ W.T
    Y_q = X_test @ Wq.T
    rel_mse = float(np.mean((Y_q - Y_ref) ** 2) / np.mean(Y_ref ** 2))
    cos = float(np.sum(Y_q * Y_ref) / (np.linalg.norm(Y_q) * np.linalg.norm(Y_ref) + 1e-12))
    return rel_mse, cos

def run_all():
    d_in, d_out, n_cal, n_test = 256, 128, 256, 256
    seeds = [11, 22, 33, 44, 55]
    regimes = ["gaussian_uniform", "heavy_tail_outliers"]
    bit_list = [4, 3]
    methods = ["RTN-PerChan", "RTN-Group64", "AWQ-Group64", "GPTQ-Group64"]
    summary = {}

    for reg in regimes:
        summary[reg] = {}
        for bits in bit_list:
            summary[reg][str(bits)] = {}
            for m in methods:
                mses, coss, times = [], [], []
                for sd in seeds:
                    rng = np.random.default_rng(sd)
                    W = rng.normal(0.0, 1.0 / np.sqrt(d_in), size=(d_out, d_in))
                    X_cal = rng.normal(0.0, 1.0, size=(n_cal, d_in))
                    X_test = rng.normal(0.0, 1.0, size=(n_test, d_in))
                    if reg == "heavy_tail_outliers":
                        out_idx = rng.choice(d_in, size=4, replace=False)
                        scales = rng.uniform(12.0, 20.0, size=4)
                        X_cal[:, out_idx] *= scales
                        X_test[:, out_idx] *= scales
                    t0 = time.perf_counter()
                    if m == "RTN-PerChan":
                        Wq = quant_dequant_group(W, bits, None)
                    elif m == "RTN-Group64":
                        Wq = quant_dequant_group(W, bits, 64)
                    elif m == "AWQ-Group64":
                        Wq = awq_quant(W, X_cal, bits, 64)
                    else:
                        Wq = gptq_quant(W, X_cal, bits, 64)
                    dt = (time.perf_counter() - t0) * 1000.0
                    rm, cs = eval_quant(W, Wq, X_test)
                    mses.append(rm)
                    coss.append(cs)
                    times.append(dt)
                bpw = bits + (16.0 / d_in if m == "RTN-PerChan" else 16.0 / 64.0)
                if m == "AWQ-Group64":
                    bpw += 16.0 / d_out  # per-channel input scale amortized across d_out
                summary[reg][str(bits)][m] = {
                    "rel_mse_mean": float(np.mean(mses)),
                    "rel_mse_std": float(np.std(mses, ddof=1)),
                    "cos_mean": float(np.mean(coss)),
                    "bpw": round(bpw, 3),
                    "cal_ms": float(np.median(times)),
                }

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "metrics.json").write_text(json.dumps(summary, indent=2) + "\n")

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=150)
    colors = {"RTN-PerChan": "#94a3b8", "RTN-Group64": "#f59e0b", "AWQ-Group64": "#2563eb", "GPTQ-Group64": "#059669"}
    x = np.arange(len(methods))
    w = 0.35
    for idx, reg in enumerate(regimes):
        ax = axes[idx]
        v4 = [summary[reg]["4"][m]["rel_mse_mean"] for m in methods]
        e4 = [summary[reg]["4"][m]["rel_mse_std"] for m in methods]
        v3 = [summary[reg]["3"][m]["rel_mse_mean"] for m in methods]
        e3 = [summary[reg]["3"][m]["rel_mse_std"] for m in methods]
        ax.bar(x - w/2, v4, w, yerr=e4, capsize=3, color="#2563eb", alpha=0.88, label="INT4")
        ax.bar(x + w/2, v3, w, yerr=e3, capsize=3, color="#ea580c", alpha=0.88, label="INT3")
        ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(methods, rotation=15, fontsize=9)
        ax.set_ylabel("Held-Out Output Relative MSE (Log)")
        ax.set_title(f"Regime: {reg} (5 seeds)")
        ax.grid(True, axis="y", which="both", alpha=0.25)
        ax.legend()
    fig.suptitle("Post-Training Quantization (PTQ): RTN vs AWQ vs GPTQ", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "ptq_int4_benchmark.png")
    plt.close(fig)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    run_all()
